"""
TAC Execution Simulator — Step-by-Step Variable State Tracker
=============================================================

Executes Three Address Code instructions one at a time, recording a
snapshot of the entire variable state after each step.  This allows
the UI to show a "debugger-like" stepping experience where the student
can see exactly how values change as the program runs.

Supported Instructions
----------------------
ASSIGN, ADD, SUB, MUL, DIV, NEG, EQ, NEQ, LT, GT, LTE, GTE,
LABEL, GOTO, IF_FALSE, PRINT

Execution Model
---------------
- Variables are stored in a flat dict[str, float|int].
- Labels are pre-scanned so GOTO/IF_FALSE can jump instantly.
- A maximum step limit prevents infinite loops from freezing the UI.
- Each step produces an ExecutionSnapshot with the instruction,
  a *copy* of the variable state, and any printed output.
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Union

from intermediate.tac_generator import TACInstruction


# ======================================================================
#  Data structures
# ======================================================================

NumericValue = Union[int, float]


@dataclass
class ExecutionSnapshot:
    """
    State of the program after executing one TAC instruction.

    Attributes
    ----------
    step : int
        1-based step number.
    instruction : TACInstruction
        The instruction that was just executed.
    instruction_index : int
        0-based index into the instruction list.
    variables : dict[str, NumericValue]
        Copy of all variable values at this point.
    output : str | None
        Printed value (if this step was a PRINT instruction).
    description : str
        Human-readable explanation of what happened.
    """
    step: int
    instruction: TACInstruction
    instruction_index: int
    variables: Dict[str, NumericValue] = field(default_factory=dict)
    output: Optional[str] = None
    description: str = ""


@dataclass
class SimulationResult:
    """
    Complete result of a TAC simulation.

    Attributes
    ----------
    snapshots : list[ExecutionSnapshot]
        One snapshot per executed instruction.
    final_variables : dict[str, NumericValue]
        Variable state at the end of execution.
    printed_output : list[str]
        All values printed during execution (in order).
    completed : bool
        True if the program ran to completion; False if it hit the step limit.
    error : str | None
        Error message if execution failed.
    """
    snapshots: List[ExecutionSnapshot] = field(default_factory=list)
    final_variables: Dict[str, NumericValue] = field(default_factory=dict)
    printed_output: List[str] = field(default_factory=list)
    completed: bool = True
    error: Optional[str] = None


# ======================================================================
#  Simulator
# ======================================================================

class TACSimulator:
    """
    Step-by-step executor for TAC instructions.

    Usage
    -----
    >>> sim = TACSimulator(max_steps=1000)
    >>> result = sim.execute(tac_instructions)
    >>> for snap in result.snapshots:
    ...     print(snap.step, snap.instruction, snap.variables)
    """

    # Operator → Python function mapping
    _ARITH = {
        "ADD": lambda a, b: a + b,
        "SUB": lambda a, b: a - b,
        "MUL": lambda a, b: a * b,
        "DIV": lambda a, b: a / b if b != 0 else float('inf'),
    }

    _CMP = {
        "EQ":  lambda a, b: 1 if a == b else 0,
        "NEQ": lambda a, b: 1 if a != b else 0,
        "LT":  lambda a, b: 1 if a < b else 0,
        "GT":  lambda a, b: 1 if a > b else 0,
        "LTE": lambda a, b: 1 if a <= b else 0,
        "GTE": lambda a, b: 1 if a >= b else 0,
    }

    def __init__(self, max_steps: int = 5000) -> None:
        self.max_steps = max_steps

    def execute(self, instructions: List[TACInstruction]) -> SimulationResult:
        """
        Execute the TAC program and return the full simulation result.
        """
        if not instructions:
            return SimulationResult(completed=True)

        # Pre-scan labels → instruction index mapping
        label_map: Dict[str, int] = {}
        for idx, instr in enumerate(instructions):
            if instr.op == "LABEL" and instr.label:
                label_map[instr.label] = idx

        variables: Dict[str, NumericValue] = {}
        snapshots: List[ExecutionSnapshot] = []
        printed: List[str] = []
        pc = 0           # program counter (instruction index)
        step_num = 0

        try:
            while pc < len(instructions):
                step_num += 1
                if step_num > self.max_steps:
                    return SimulationResult(
                        snapshots=snapshots,
                        final_variables=deepcopy(variables),
                        printed_output=printed,
                        completed=False,
                        error=f"Execution halted: exceeded {self.max_steps} step limit "
                              f"(possible infinite loop).",
                    )

                instr = instructions[pc]
                output_val = None
                description = ""
                next_pc = pc + 1  # default: advance to next instruction

                # --- LABEL: no-op, just a marker ---
                if instr.op == "LABEL":
                    description = f"Label {instr.label}"

                # --- GOTO: unconditional jump ---
                elif instr.op == "GOTO":
                    target = instr.result
                    if target in label_map:
                        next_pc = label_map[target]
                        description = f"Jump to {target}"
                    else:
                        description = f"Jump to {target} (label not found!)"

                # --- IF_FALSE: conditional jump ---
                elif instr.op == "IF_FALSE":
                    cond_val = self._resolve(instr.arg1, variables)
                    target = instr.result
                    if cond_val == 0 or cond_val == 0.0:
                        if target in label_map:
                            next_pc = label_map[target]
                        description = f"Condition {instr.arg1}={cond_val} is false → jump to {target}"
                    else:
                        description = f"Condition {instr.arg1}={cond_val} is true → continue"

                # --- PRINT ---
                elif instr.op == "PRINT":
                    val = self._resolve(instr.arg1, variables)
                    formatted = self._format_value(val)
                    printed.append(formatted)
                    output_val = formatted
                    description = f"Print {instr.arg1} = {formatted}"

                # --- ASSIGN ---
                elif instr.op == "ASSIGN":
                    val = self._resolve(instr.arg1, variables)
                    variables[instr.result] = val
                    description = f"{instr.result} = {self._format_value(val)}"

                # --- NEG (unary) ---
                elif instr.op == "NEG":
                    val = self._resolve(instr.arg1, variables)
                    result_val = -val
                    variables[instr.result] = result_val
                    description = f"{instr.result} = -{instr.arg1} = {self._format_value(result_val)}"

                # --- Arithmetic operations ---
                elif instr.op in self._ARITH:
                    a = self._resolve(instr.arg1, variables)
                    b = self._resolve(instr.arg2, variables)
                    result_val = self._ARITH[instr.op](a, b)
                    variables[instr.result] = result_val
                    op_sym = {
                        "ADD": "+", "SUB": "-", "MUL": "*", "DIV": "/",
                    }[instr.op]
                    description = (
                        f"{instr.result} = {instr.arg1}({self._format_value(a)}) "
                        f"{op_sym} {instr.arg2}({self._format_value(b)}) "
                        f"= {self._format_value(result_val)}"
                    )

                # --- Comparison operations ---
                elif instr.op in self._CMP:
                    a = self._resolve(instr.arg1, variables)
                    b = self._resolve(instr.arg2, variables)
                    result_val = self._CMP[instr.op](a, b)
                    variables[instr.result] = result_val
                    op_sym = {
                        "EQ": "==", "NEQ": "!=", "LT": "<",
                        "GT": ">", "LTE": "<=", "GTE": ">=",
                    }[instr.op]
                    description = (
                        f"{instr.result} = {instr.arg1}({self._format_value(a)}) "
                        f"{op_sym} {instr.arg2}({self._format_value(b)}) "
                        f"= {self._format_value(result_val)}"
                    )

                else:
                    description = f"Unknown instruction: {instr.op}"

                # Record snapshot
                snapshots.append(ExecutionSnapshot(
                    step=step_num,
                    instruction=instr,
                    instruction_index=pc,
                    variables=deepcopy(variables),
                    output=output_val,
                    description=description,
                ))

                pc = next_pc

        except Exception as e:
            return SimulationResult(
                snapshots=snapshots,
                final_variables=deepcopy(variables),
                printed_output=printed,
                completed=False,
                error=f"Runtime error at step {step_num}: {str(e)}",
            )

        return SimulationResult(
            snapshots=snapshots,
            final_variables=deepcopy(variables),
            printed_output=printed,
            completed=True,
        )

    # ------------------------------------------------------------------
    #  Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _resolve(name: Optional[str], variables: Dict[str, NumericValue]) -> NumericValue:
        """
        Resolve a name to its numeric value.
        If name is a literal (int or float string), parse it.
        If name is a variable, look it up.
        """
        if name is None:
            return 0
        # Try parsing as a number first
        try:
            if "." in name:
                return float(name)
            return int(name)
        except ValueError:
            pass
        # Look up in variable table
        return variables.get(name, 0)

    @staticmethod
    def _format_value(val: NumericValue) -> str:
        """Format a numeric value for display."""
        if isinstance(val, float) and val == int(val):
            return str(int(val))
        if isinstance(val, float):
            return f"{val:.4f}".rstrip("0").rstrip(".")
        return str(val)
