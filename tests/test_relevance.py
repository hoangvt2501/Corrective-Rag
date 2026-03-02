from src.retrieval.retriever import Retriever
r = Retriever()
results = r.retrieve('hoc phi', top_k=2)
for res in results:
    print(f'=== parent_id={res["parent_id"]} ===')
    print(res['content'])
    print()
