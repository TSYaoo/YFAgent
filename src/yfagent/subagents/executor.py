from concurrent.futures import ThreadPoolExecutor
class SubAgentExecutor:
    def __init__(self, max_workers=3): self.max_workers=max_workers
    def map(self, function, items):
        with ThreadPoolExecutor(max_workers=self.max_workers) as pool: return list(pool.map(function, items))
