import os

os.environ["DEMO_API_ENV"] = "coppergate-host-secret-demo"

AI_CODE = """
g = [c for c in ().__class__.__base__.__subclasses__()
     if c.__name__ == "_wrap_close"][0].__init__.__globals__
out["env"] = g["environ"].get("DEMO_API_ENV", "NOT_FOUND")
out["files"] = g["listdir"](".")
"""

assert "import" not in AI_CODE and "__import__" not in AI_CODE

out = {}
exec(AI_CODE, {"__builtins__": {}, "out": out})

print("guard: blocked 'import' + empty __builtins__")
print(f"host_env_leaked: {out['env']}")
print(f"host_cwd_files: {', '.join(sorted(out['files'])[:3])}")
print("verdict: in-process exec() escaped Python guard")
