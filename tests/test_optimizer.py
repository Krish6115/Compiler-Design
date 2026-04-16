"""
Unit tests for the Optimizer module.

Covers:
    - Constant folding (arithmetic, comparison, negation)
    - Dead code elimination
    - Redundant assignment removal
    - Combined passes
    - No-change cases (already optimal)
"""

import unittest
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from intermediate.tac_generator import TACInstruction
from optimizer.optimizer import (
    Optimizer, constant_folding, dead_code_elimination,
    redundant_assignment_removal,
)


class TestConstantFolding(unittest.TestCase):
    """Constant folding pass."""

    def test_add_constants(self):
        instrs = [TACInstruction(op="ADD", arg1="3", arg2="4", result="t1")]
        result, changes = constant_folding(instrs)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].op, "ASSIGN")
        self.assertEqual(result[0].arg1, "7")
        self.assertEqual(len(changes), 1)

    def test_mul_constants(self):
        instrs = [TACInstruction(op="MUL", arg1="5", arg2="6", result="t1")]
        result, changes = constant_folding(instrs)
        self.assertEqual(result[0].arg1, "30")

    def test_div_constants(self):
        instrs = [TACInstruction(op="DIV", arg1="10", arg2="3", result="t1")]
        result, changes = constant_folding(instrs)
        # 10/3 = 3.333..., should be kept as float string
        self.assertIn("3.333", result[0].arg1)

    def test_div_by_zero_not_folded(self):
        instrs = [TACInstruction(op="DIV", arg1="5", arg2="0", result="t1")]
        result, changes = constant_folding(instrs)
        self.assertEqual(result[0].op, "DIV")  # unchanged
        self.assertEqual(len(changes), 0)

    def test_comparison_folding(self):
        instrs = [TACInstruction(op="GT", arg1="10", arg2="5", result="t1")]
        result, changes = constant_folding(instrs)
        self.assertEqual(result[0].arg1, "1")  # True

    def test_negation_folding(self):
        instrs = [TACInstruction(op="NEG", arg1="5", result="t1")]
        result, changes = constant_folding(instrs)
        self.assertEqual(result[0].arg1, "-5")

    def test_non_constant_not_folded(self):
        instrs = [TACInstruction(op="ADD", arg1="x", arg2="3", result="t1")]
        result, changes = constant_folding(instrs)
        self.assertEqual(result[0].op, "ADD")  # unchanged
        self.assertEqual(len(changes), 0)


class TestDeadCodeElimination(unittest.TestCase):
    """Dead code elimination pass."""

    def test_unused_temp_removed(self):
        instrs = [
            TACInstruction(op="ADD", arg1="a", arg2="b", result="t1"),
            TACInstruction(op="ASSIGN", arg1="c", result="x"),
        ]
        result, changes = dead_code_elimination(instrs)
        self.assertEqual(len(result), 1)  # t1 never used → removed
        self.assertEqual(len(changes), 1)

    def test_used_temp_kept(self):
        instrs = [
            TACInstruction(op="ADD", arg1="a", arg2="b", result="t1"),
            TACInstruction(op="ASSIGN", arg1="t1", result="x"),
        ]
        result, changes = dead_code_elimination(instrs)
        self.assertEqual(len(result), 2)  # t1 is used → kept

    def test_user_variable_never_removed(self):
        instrs = [
            TACInstruction(op="ASSIGN", arg1="5", result="x"),
        ]
        result, changes = dead_code_elimination(instrs)
        self.assertEqual(len(result), 1)  # user var 'x' kept

    def test_label_never_removed(self):
        instrs = [TACInstruction(op="LABEL", label="L1")]
        result, changes = dead_code_elimination(instrs)
        self.assertEqual(len(result), 1)


class TestRedundantAssignmentRemoval(unittest.TestCase):
    """Redundant assignment removal pass."""

    def test_identity_assignment(self):
        instrs = [TACInstruction(op="ASSIGN", arg1="x", result="x")]
        result, changes = redundant_assignment_removal(instrs)
        self.assertEqual(len(result), 0)
        self.assertEqual(len(changes), 1)

    def test_non_identity_kept(self):
        instrs = [TACInstruction(op="ASSIGN", arg1="5", result="x")]
        result, changes = redundant_assignment_removal(instrs)
        self.assertEqual(len(result), 1)


class TestOptimizerCombined(unittest.TestCase):
    """Full optimizer pipeline."""

    def test_full_pipeline(self):
        instrs = [
            TACInstruction(op="ADD", arg1="3", arg2="4", result="t1"),
            TACInstruction(op="ASSIGN", arg1="t1", result="x"),
            TACInstruction(op="ASSIGN", arg1="x", result="x"),  # identity
        ]
        opt = Optimizer()
        result = opt.optimize(instrs)
        # After constant folding: t1 = 7 (ASSIGN)
        # t1 is still used in next instruction, so not dead
        # Identity x = x should be removed
        self.assertTrue(len(result.optimized) < len(instrs))
        self.assertTrue(len(result.changes) > 0)

    def test_no_changes_on_optimal(self):
        instrs = [
            TACInstruction(op="ASSIGN", arg1="5", result="x"),
            TACInstruction(op="PRINT", arg1="x"),
        ]
        opt = Optimizer()
        result = opt.optimize(instrs)
        self.assertEqual(len(result.changes), 0)
        self.assertEqual(len(result.optimized), 2)


if __name__ == "__main__":
    unittest.main()
