import unittest
from src.state import AgentState
from src.graph import build_graph
from langgraph.checkpoint.memory import MemorySaver

class TestGraphStructure(unittest.TestCase):

    def setUp(self):
        # In-memory checkpointer; no API key needed to build the graph
        self.graph = build_graph(checkpointer=MemorySaver())

    def test_graph_compilation(self):
        """Test that the graph compiles without errors."""
        self.assertIsNotNone(self.graph)

    def test_initial_state(self):
        """Test the state definition."""
        state = AgentState(messages=[], next="")
        self.assertEqual(state["messages"], [])

    def test_nodes_exist(self):
        """Test that all required nodes are present in the graph."""
        nodes = self.graph.nodes
        self.assertIn("Supervisor", nodes)
        self.assertIn("Senior_Researcher", nodes)
        self.assertIn("Content_Strategist", nodes)
        self.assertIn("SEO_Optimizer", nodes)
        self.assertIn("Visual_Designer", nodes)
        self.assertIn("Compliance_Officer", nodes)

if __name__ == '__main__':
    unittest.main()
