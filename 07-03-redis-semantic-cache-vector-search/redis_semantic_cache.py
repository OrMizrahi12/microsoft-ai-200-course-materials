import os, struct, redis
from redis.commands.search.field import TagField, TextField, VectorField
from redis.commands.search.index_definition import IndexDefinition, IndexType
from redis.commands.search.query import Query
from redis_entraid.cred_provider import create_from_default_azure_credential
TTL, pack = 300, lambda v: struct.pack("<8f", *v)
cp = create_from_default_azure_credential(("https://redis.azure.com/.default",))
r = redis.Redis(host=os.environ["REDIS_HOST"], port=10000, ssl=True,
    decode_responses=False, credential_provider=cp); ft = r.ft("idx:semcache")
def reset_index():
    try: ft.dropindex(True)
    except redis.ResponseError: pass
    f = (TagField("port"), TextField("answer"), VectorField("vec", "HNSW",
        {"TYPE": "FLOAT32", "DIM": 8, "DISTANCE_METRIC": "COSINE"}))
    d = IndexDefinition(["semcache:"], index_type=IndexType.HASH)
    ft.create_index(f, definition=d)
def knn(p, v):
    q = Query(f"(@port:{{{p}}})=>[KNN 1 @vec $blob AS dist]").dialect(2)
    q.return_fields("answer", "dist").sort_by("dist")
    return ft.search(q, query_params={"blob": pack(v)}).docs
if __name__ == "__main__": reset_index(); print("idx:semcache ready")
