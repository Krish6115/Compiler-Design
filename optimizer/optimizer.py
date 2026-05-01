"""
Code Optimizer — Peephole Optimization on TAC
=============================================

Applies a series of local (peephole) optimisation passes to the TAC
instruction list.  Each pass scans the instruction sequence and applies
a specific transformation, producing a new list (no in-place mutation).

Optimisation Passes
-------------------
1. **Constant Folding** — evaluate operations where both operands are
   compile-time constants.  e.g.  t1 = 3 + 4  →  t1 = 7

2. **Dead Code Elimination** — remove assignments to temporaries (tN)
   that are never read by any subsequent instruction.

3. **Redundant Assignment Removal** — remove identity assignments
   (x = x) and collapse chains where a temp is assigned and then
   immediately used only once to assign to another variable.

Each pass records what it changed so the UI can show a before/after diff.
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
from typing import List, Set, Optional

from intermediate.tac_generator import TACInstruction


# ======================================================================
#  Optimisation result container
# ======================================================================

@dataclass
class OptimizationResult:
    """
    Result of running the optimizer.

    Attributes
    ----------
    original : list[TACInstruction]
        The unmodified TAC instructions.
    optimized : list[TACInstruction]
        The instructions after all passes.
    changes : list[str]
        Human-readable descriptions of each change made.
    pass_results : list[PassResult]
        Per-pass breakdown.
    """
    original: List[TACInstruction] = field(default_factory=list)
    optimized: List[TACInstruction] = field(default_factory=list)
    changes: List[str] = field(default_factory=list)
    pass_results: List["PassResult"] = field(default_factory=list)


@dataclass
class PassResult:
    """Result of a single optimisation pass."""
    name: str
    instructions_before: int
    instructions_after: int
    changes: List[str] = field(default_factory=list)


# ======================================================================
#  Helper: check if a string is a numeric constant
# ======================================================================

def _is_const(val: Optional[str]) -> bool:
    """Return True if val represents an integer or float constant."""
    if val is None:
        return False
    try:
        float(val)
        return True
    except (ValueError, TypeError):
        return False


def _eval_const(val: str) -> float:
    """Parse a constant string to a number."""
    return float(val)


def _format_const(result: float) -> str:
    """Format a computed constant — use int format if it's a whole number."""
    if result == int(result):
        return str(int(result))
    return str(result)


# ======================================================================
#  Pass 1: Constant Folding
# ======================================================================

def constant_folding(instrs: List[TACInstruction]) -> tuple[List[TACInstruction], List[str]]:
    """
    Evaluate instructions where both operands are constants.

    Example:
        t1 = 3 + 4   →   t1 = 7
    """
    result: List[TACInstruction] = []
    changes: List[str] = []

    _ARITH = {"ADD", "SUB", "MUL", "DIV"}
    _CMP = {"EQ", "NEQ", "LT", "GT", "LTE", "GTE"}
    _foldable = _ARITH | _CMP

    for instr in instrs:
        if instr.op in _foldable and _is_const(instr.arg1) and _is_const(instr.arg2):
            a = _eval_const(instr.arg1)
            b = _eval_const(instr.arg2)

            try:
                if instr.op == "ADD":
                    val = a + b
                elif instr.op == "SUB":
                    val = a - b
                elif instr.op == "MUL":
                    val = a * b
                elif instr.op == "DIV":
                    if b == 0:
                        result.append(instr)  # can't fold division by zero
                        continue
                    val = a / b
                elif instr.op == "EQ":
                    val = 1 if a == b else 0
                elif instr.op == "NEQ":
                    val = 1 if a != b else 0
                elif instr.op == "LT":
                    val = 1 if a < b else 0
                elif instr.op == "GT":
                    val = 1 if a > b else 0
                elif instr.op == "LTE":
                    val = 1 if a <= b else 0
                elif instr.op == "GTE":
                    val = 1 if a >= b else 0
                else:
                    result.append(instr)
                    continue

                folded = _format_const(val)
                changes.append(
                    f"Constant fold: {instr.result} = {instr.arg1} "
                    f"{instr.op} {instr.arg2}  →  {instr.result} = {folded}"
                )
                result.append(TACInstruction(
                    op="ASSIGN",
                    arg1=folded,
                    result=instr.result,
                    source_line=instr.source_line,
                ))
            except Exception:
                result.append(instr)
        elif instr.op == "NEG" and _is_const(instr.arg1):
            val = -_eval_const(instr.arg1)
            folded = _format_const(val)
            changes.append(
                f"Constant fold: {instr.result} = -{instr.arg1}  →  "
                f"{instr.result} = {folded}"
            )
            result.append(TACInstruction(
                op="ASSIGN",
                arg1=folded,
                result=instr.result,
                source_line=instr.source_line,
            ))
        else:
            result.append(instr)

    return result, changes


# ======================================================================
#  Pass 2: Dead Code Elimination
# ======================================================================

def dead_code_elimination(instrs: List[TACInstruction]) -> tuple[List[TACInstruction], List[str]]:
    """
    Remove assignments to temporaries (tN) that are never read.

    A temporary is "dead" if its result name (starting with 't' followed
    by digits) never appears as arg1 or arg2 in any other instruction.
    """
    # Collect all names that are *read* (appear as arg1 or arg2)
    read_names: Set[str] = set()
    for instr in instrs:
        if instr.arg1:
            read_names.add(instr.arg1)
        if instr.arg2:
            read_names.add(instr.arg2)

    result: List[TACInstruction] = []
    changes: List[str] = []

    for instr in instrs:
        # Eliminate assignments to any variable (temp or user) that is never read
        if (instr.result
                and instr.result not in read_names
                and instr.op not in ("LABEL", "GOTO", "IF_FALSE", "PRINT")):
            changes.append(
                f"Dead code: removed '{instr}' — "
                f"'{instr.result}' is never used"
            )
            continue
        result.append(instr)

    return result, changes


# ======================================================================
#  Pass 3: Redundant Assignment Removal
# ======================================================================

def redundant_assignment_removal(instrs: List[TACInstruction]) -> tuple[List[TACInstruction], List[str]]:
    """
    Remove identity assignments (x = x) and collapse simple temp chains.

    An identity assignment is:  x = x  (ASSIGN where arg1 == result)
    """
    result: List[TACInstruction] = []
    changes: List[str] = []

    for instr in instrs:
        # Identity assignment: x = x
        if instr.op == "ASSIGN" and instr.arg1 == instr.result:
            changes.append(
                f"Redundant: removed '{instr.result} = {instr.arg1}' — identity assignment"
            )
            continue
        result.append(instr)

    return result, changes


# ======================================================================
#  Pass 4: Algebraic Simplification
# ======================================================================

def algebraic_simplification(instrs: List[TACInstruction]) -> tuple[List[TACInstruction], List[str]]:
    """
    Simplify arithmetic expressions with identity values (0 and 1).
    """
    result: List[TACInstruction] = []
    changes: List[str] = []

    for instr in instrs:
        if instr.op in ("ADD", "SUB", "MUL", "DIV"):
            a1 = instr.arg1
            a2 = instr.arg2
            if instr.op == "ADD":
                if _is_const(a1) and _eval_const(a1) == 0:
                    changes.append(f"Algebraic simplification: 0 + {a2}  →  {a2}")
                    result.append(TACInstruction("ASSIGN", arg1=a2, result=instr.result, source_line=instr.source_line))
                    continue
                elif _is_const(a2) and _eval_const(a2) == 0:
                    changes.append(f"Algebraic simplification: {a1} + 0  →  {a1}")
                    result.append(TACInstruction("ASSIGN", arg1=a1, result=instr.result, source_line=instr.source_line))
                    continue
            elif instr.op == "SUB":
                if _is_const(a2) and _eval_const(a2) == 0:
                    changes.append(f"Algebraic simplification: {a1} - 0  →  {a1}")
                    result.append(TACInstruction("ASSIGN", arg1=a1, result=instr.result, source_line=instr.source_line))
                    continue
            elif instr.op == "MUL":
                if _is_const(a1):
                    val = _eval_const(a1)
                    if val == 1:
                        changes.append(f"Algebraic simplification: 1 * {a2}  →  {a2}")
                        result.append(TACInstruction("ASSIGN", arg1=a2, result=instr.result, source_line=instr.source_line))
                        continue
                    elif val == 0:
                        changes.append(f"Algebraic simplification: 0 * {a2}  →  0")
                        result.append(TACInstruction("ASSIGN", arg1="0", result=instr.result, source_line=instr.source_line))
                        continue
                if _is_const(a2):
                    val = _eval_const(a2)
                    if val == 1:
                        changes.append(f"Algebraic simplification: {a1} * 1  →  {a1}")
                        result.append(TACInstruction("ASSIGN", arg1=a1, result=instr.result, source_line=instr.source_line))
                        continue
                    elif val == 0:
                        changes.append(f"Algebraic simplification: {a1} * 0  →  0")
                        result.append(TACInstruction("ASSIGN", arg1="0", result=instr.result, source_line=instr.source_line))
                        continue
            elif instr.op == "DIV":
                if _is_const(a2) and _eval_const(a2) == 1:
                    changes.append(f"Algebraic simplification: {a1} / 1  →  {a1}")
                    result.append(TACInstruction("ASSIGN", arg1=a1, result=instr.result, source_line=instr.source_line))
                    continue
        
        result.append(instr)
    return result, changes


# ======================================================================
#  Pass 5: Constant Propagation
# ======================================================================

def constant_propagation(instrs: List[TACInstruction]) -> tuple[List[TACInstruction], List[str]]:
    """
    Forward propagate constant assignments to subsequent uses within a basic block.
    """
    constants: dict[str, str] = {}
    result: List[TACInstruction] = []
    changes: List[str] = []

    for instr in instrs:
        if instr.op in ("LABEL", "GOTO", "IF_FALSE"):
            constants.clear()
            result.append(instr)
            continue
            
        new_instr = deepcopy(instr)
        if new_instr.arg1 in constants:
            old = new_instr.arg1
            new_instr.arg1 = constants[old]
            changes.append(f"Constant propagated: {old}  →  {constants[old]}")
        if new_instr.arg2 in constants:
            old = new_instr.arg2
            new_instr.arg2 = constants[old]
            changes.append(f"Constant propagated: {old}  →  {constants[old]}")
            
        if new_instr.op == "ASSIGN" and _is_const(new_instr.arg1):
            constants[new_instr.result] = new_instr.arg1
        elif new_instr.result:
            if new_instr.result in constants:
                del constants[new_instr.result]
                
        result.append(new_instr)
        
    return result, changes


# ======================================================================
#  Pass 6: Copy Propagation
# ======================================================================

def copy_propagation(instrs: List[TACInstruction]) -> tuple[List[TACInstruction], List[str]]:
    """
    Forward propagate variable-to-variable assignments within a basic block.
    """
    copies: dict[str, str] = {}
    result: List[TACInstruction] = []
    changes: List[str] = []

    for instr in instrs:
        if instr.op in ("LABEL", "GOTO", "IF_FALSE"):
            copies.clear()
            result.append(instr)
            continue
            
        new_instr = deepcopy(instr)
        if new_instr.arg1 in copies:
            old = new_instr.arg1
            new_instr.arg1 = copies[old]
            changes.append(f"Copy propagated: {old}  →  {copies[old]}")
        if new_instr.arg2 in copies:
            old = new_instr.arg2
            new_instr.arg2 = copies[old]
            changes.append(f"Copy propagated: {old}  →  {copies[old]}")
            
        if new_instr.op == "ASSIGN" and new_instr.arg1 and not _is_const(new_instr.arg1):
            copies[new_instr.result] = new_instr.arg1
        elif new_instr.result:
            if new_instr.result in copies:
                del copies[new_instr.result]
            keys_to_delete = [k for k, v in copies.items() if v == new_instr.result]
            for k in keys_to_delete:
                del copies[k]
                
        result.append(new_instr)
        
    return result, changes


# ======================================================================
#  Pass 7: Control Flow Simplification
# ======================================================================

def control_flow_simplification(instrs: List[TACInstruction]) -> tuple[List[TACInstruction], List[str]]:
    """
    Simplify conditional branches with constant conditions and remove unreachable code.
    """
    changes: List[str] = []
    
    # 1. Simplify branches
    pass1: List[TACInstruction] = []
    for instr in instrs:
        if instr.op == "IF_FALSE" and _is_const(instr.arg1):
            val = _eval_const(instr.arg1)
            if val == 0:
                changes.append(f"Control flow simplified: if_false 0 goto {instr.result}  →  goto {instr.result}")
                pass1.append(TACInstruction("GOTO", result=instr.result, source_line=instr.source_line))
            else:
                changes.append(f"Control flow simplified: if_false {instr.arg1} goto {instr.result}  →  removed")
            continue
        pass1.append(instr)
        
    # 2. Remove unreachable instructions (immediately following GOTO)
    used_labels = set(instr.result for instr in pass1 if instr.op in ("GOTO", "IF_FALSE"))
    pass2: List[TACInstruction] = []
    reachable = True
    for instr in pass1:
        if instr.op == "LABEL":
            if not reachable and instr.label in used_labels:
                reachable = True
                
        if reachable:
            pass2.append(instr)
        else:
            changes.append(f"Control flow simplified: unreachable instruction '{instr}' removed")
            
        if instr.op == "GOTO":
            reachable = False
            
    # 3. Remove redundant GOTOs and unused labels
    used_labels = set(instr.result for instr in pass2 if instr.op in ("GOTO", "IF_FALSE"))
    final_result: List[TACInstruction] = []
    
    for i, instr in enumerate(pass2):
        if instr.op == "GOTO":
            j = i + 1
            redundant = False
            while j < len(pass2):
                if pass2[j].op == "LABEL":
                    if pass2[j].label == instr.result:
                        redundant = True
                        break
                    elif pass2[j].label in used_labels:
                        break
                else:
                    break
                j += 1
                
            if redundant:
                changes.append(f"Control flow simplified: redundant goto {instr.result} removed")
                continue
                
        if instr.op == "LABEL":
            if instr.label not in used_labels:
                changes.append(f"Control flow simplified: unused label {instr.label} removed")
                continue
                
        final_result.append(instr)
            
    return final_result, changes


# ======================================================================
#  Optimizer (runs all passes in sequence)
# ======================================================================

class Optimizer:
    """
    Run all peephole and data-flow optimisation passes on a TAC instruction list
    in a loop until a fixed point is reached (no further changes).

    Usage
    -----
    >>> opt = Optimizer()
    >>> result = opt.optimize(tac_instructions)
    >>> print(result.changes)
    """

    # Ordered list of (pass_name, pass_function) pairs
    _PASSES = [
        ("Constant Propagation", constant_propagation),
        ("Constant Folding", constant_folding),
        ("Algebraic Simplification", algebraic_simplification),
        ("Copy Propagation", copy_propagation),
        ("Control Flow Simplification", control_flow_simplification),
        ("Redundant Assignment Removal", redundant_assignment_removal),
        ("Dead Code Elimination", dead_code_elimination),
    ]

    def optimize(self, instructions: List[TACInstruction]) -> OptimizationResult:
        """
        Run all optimisation passes and return the result.

        Parameters
        ----------
        instructions : list[TACInstruction]
            The original TAC instruction list.

        Returns
        -------
        OptimizationResult
            Contains original, optimized, changes, and per-pass details.
        """
        original = deepcopy(instructions)
        current = deepcopy(instructions)
        all_changes: List[str] = []
        pass_results: List[PassResult] = []

        max_iterations = 10
        for iteration in range(max_iterations):
            iteration_changes = 0
            for pass_name, pass_fn in self._PASSES:
                before_count = len(current)
                current, changes = pass_fn(current)
                after_count = len(current)

                if changes:
                    pass_results.append(PassResult(
                        name=f"{pass_name} (Iter {iteration+1})",
                        instructions_before=before_count,
                        instructions_after=after_count,
                        changes=changes,
                    ))
                    all_changes.extend(changes)
                    iteration_changes += len(changes)
            
            if iteration_changes == 0:
                break

        return OptimizationResult(
            original=original,
            optimized=current,
            changes=all_changes,
            pass_results=pass_results,
        )
