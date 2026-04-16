"""Intermediate Code Generation module for the Compiler Phase Visualizer."""
from .tac_generator import TACGenerator, TACInstruction
from .simulator import TACSimulator, SimulationResult, ExecutionSnapshot
from .cfg import CFGBuilder, BasicBlock
