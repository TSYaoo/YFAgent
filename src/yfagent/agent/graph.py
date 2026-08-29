class AgentGraph:
    """轻量流程图容器，按节点名称顺序执行。"""
    def __init__(self):
        self.nodes, self.edges = {}, {}
    def add_node(self, name, function):
        self.nodes[name] = function
        return self
    def add_edge(self, source, target):
        self.edges[source] = target
        return self
    def invoke(self, state):
        current = "start"
        while current in self.nodes:
            state = self.nodes[current](state)
            current = self.edges.get(current, "end")
        return state

def create_graph(nodes=None):
    graph = AgentGraph()
    for name, function in (nodes or {}).items():
        graph.add_node(name, function)
    return graph
