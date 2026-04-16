"""
Control Flow Graph (CFG) Generator from TAC
============================================

Builds a CFG from TAC instructions by partitioning them into basic blocks
and connecting blocks via edges for fall-through, GOTO, and IF_FALSE jumps.

A **basic block** starts at:
  - The first instruction
  - Any instruction that is a LABEL
  - Any instruction immediately following a GOTO or IF_FALSE

A basic block ends at:
  - A GOTO or IF_FALSE instruction
  - The instruction before a LABEL
  - The last instruction

The output is a Graphviz DOT string for rendering with `st.graphviz_chart()`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Set

from intermediate.tac_generator import TACInstruction


# ======================================================================
#  Data structures
# ======================================================================

@dataclass
class BasicBlock:
    """
    A maximal sequence of instructions with no branches in or out
    (except at the first and last positions).

    Attributes
    ----------
    id : int
        Unique block identifier.
    label : str | None
        The label at the start of this block (if any).
    instructions : list[TACInstruction]
        The TAC instructions in this block.
    start_index : int
        Index of the first instruction in the original instruction list.
    successors : list[int]
        IDs of blocks this block can transfer control to.
    """
    id: int
    label: Optional[str] = None
    instructions: List[TACInstruction] = field(default_factory=list)
    start_index: int = 0
    successors: List[int] = field(default_factory=list)


# ======================================================================
#  CFG Builder
# ======================================================================

class CFGBuilder:
    """
    Build a Control Flow Graph from a list of TAC instructions.

    Usage
    -----
    >>> builder = CFGBuilder()
    >>> blocks = builder.build(tac_instructions)
    >>> dot = builder.to_dot(blocks)
    """

    def build(self, instructions: List[TACInstruction]) -> List[BasicBlock]:
        """
        Partition TAC instructions into basic blocks and compute edges.

        Returns a list of BasicBlock objects with successor edges populated.
        """
        if not instructions:
            return []

        # Step 1: Identify leader indices (start of each basic block)
        leaders: Set[int] = {0}  # first instruction is always a leader

        for i, instr in enumerate(instructions):
            if instr.op == "LABEL":
                leaders.add(i)
            elif instr.op in ("GOTO", "IF_FALSE"):
                # The instruction after a branch is a leader
                if i + 1 < len(instructions):
                    leaders.add(i + 1)
                # The target label's instruction is a leader (handled by LABEL case)

        sorted_leaders = sorted(leaders)

        # Step 2: Create basic blocks
        blocks: List[BasicBlock] = []
        leader_to_block: dict[int, int] = {}  # leader_index → block_id

        for block_id, leader_idx in enumerate(sorted_leaders):
            # Find the end of this block (the next leader or end of instructions)
            if block_id + 1 < len(sorted_leaders):
                end_idx = sorted_leaders[block_id + 1]
            else:
                end_idx = len(instructions)

            block_instrs = instructions[leader_idx:end_idx]
            label = None
            if block_instrs and block_instrs[0].op == "LABEL":
                label = block_instrs[0].label

            block = BasicBlock(
                id=block_id,
                label=label,
                instructions=block_instrs,
                start_index=leader_idx,
            )
            blocks.append(block)
            leader_to_block[leader_idx] = block_id

        # Build label → block_id mapping
        label_to_block: dict[str, int] = {}
        for block in blocks:
            if block.label:
                label_to_block[block.label] = block.id

        # Step 3: Compute successor edges
        for block in blocks:
            if not block.instructions:
                continue

            last = block.instructions[-1]

            if last.op == "GOTO":
                # Unconditional jump — only successor is the target
                target = last.result
                if target in label_to_block:
                    block.successors.append(label_to_block[target])

            elif last.op == "IF_FALSE":
                # Conditional jump — two successors:
                # 1. Fall-through (next block)
                next_block_idx = block.id + 1
                if next_block_idx < len(blocks):
                    block.successors.append(next_block_idx)
                # 2. Jump target
                target = last.result
                if target in label_to_block:
                    target_id = label_to_block[target]
                    if target_id not in block.successors:
                        block.successors.append(target_id)

            else:
                # Normal fall-through
                next_block_idx = block.id + 1
                if next_block_idx < len(blocks):
                    block.successors.append(next_block_idx)

        return blocks

    def to_dot(self, blocks: List[BasicBlock]) -> str:
        """
        Generate a Graphviz DOT string for the CFG.

        Each node is a basic block showing its instructions.
        Edges show control flow between blocks.
        """
        lines: list[str] = []

        for block in blocks:
            # Build block label with instructions
            block_name = f"B{block.id}"
            if block.label:
                header = f"[{block.label}]"
            else:
                header = f"Block {block.id}"

            # Format instructions (max 8 lines, then "...")
            instr_lines = []
            for instr in block.instructions[:8]:
                text = str(instr).strip()
                # Escape for DOT HTML-like labels
                text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                text = text.replace('"', "&quot;")
                instr_lines.append(text)
            if len(block.instructions) > 8:
                instr_lines.append(f"... +{len(block.instructions) - 8} more")

            instr_text = "\\l".join(instr_lines) + "\\l"

            # Determine block color based on content
            has_branch = any(i.op in ("GOTO", "IF_FALSE") for i in block.instructions)
            has_label = block.label is not None
            if has_branch:
                color = "#d2a8ff"     # purple for branch blocks
                border = "#8b5cf6"
            elif any(i.op == "PRINT" for i in block.instructions):
                color = "#79c0ff"     # blue for I/O blocks
                border = "#388bfd"
            else:
                color = "#3fb950"     # green for sequential blocks
                border = "#238636"

            lines.append(
                f'  {block_name} ['
                f'label="{header}\\n{instr_text}", '
                f'shape=box, style="filled,rounded", '
                f'fillcolor="{color}20", color="{border}", '
                f'fontcolor="#e6edf3", fontname="JetBrains Mono", fontsize=10, '
                f'penwidth=1.5'
                f'];'
            )

        # Edges
        for block in blocks:
            block_name = f"B{block.id}"
            for succ_id in block.successors:
                succ_name = f"B{succ_id}"
                # Color edges: red for backward edges (loops), blue for forward
                is_back_edge = succ_id <= block.id
                edge_color = "#f85149" if is_back_edge else "#58a6ff"
                edge_style = "bold" if is_back_edge else ""
                lines.append(
                    f'  {block_name} -> {succ_name} '
                    f'[color="{edge_color}", penwidth=1.5'
                    + (f', style="{edge_style}"' if edge_style else '')
                    + f'];'
                )

        dot = (
            "digraph CFG {\n"
            '  bgcolor="#0d1117";\n'
            "  rankdir=TB;\n"
            "  node [margin=0.2];\n"
            + "\n".join(lines)
            + "\n}"
        )
        return dot
