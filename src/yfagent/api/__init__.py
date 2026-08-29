class AgentAPI:
    """供桌面端或 Web 层调用的同步接口。"""
    def __init__(self, runner):
        self.runner = runner
    def submit(self, query: str):
        return self.runner.handle(query)
