#!/usr/bin/env python3
# AmSCjobManager smoke test against bnl-lqcd-iri over the SSH tunnel.
# Run from the AmSCjobManager repo root, with the tunnel up (localhost:8000 -> quadro):
#     cd <AmSCjobManager checkout>
#     python3 bnl_smoke_remote.py
# Drives: register 'bnl' impl -> resolve -> mkdir -> compute submit/monitor -> ls.
# Execution happens on quadro (the IRI server); this client only orchestrates.
import sys, time, json
sys.path.insert(0, "src")
from amscjobmanager.iri_api.config import registerImplementation
from amscjobmanager.iri_api.state import setupImplementationClient
from amscjobmanager.iri_api.compute import executeJob, getJobState
from amscjobmanager.iri_api.filesystem import remoteMkdir, remoteLs

registerImplementation("bnl", {
    "api_version": 1,
    "api_base": "http://localhost:8000/api/v2",          # the tunnel endpoint
    "status_resources_supports_filters": True,
    "storage_iriapi_group": "bnl-lqcd",
    "storage_resource_type": "storage",
    "unsupported_filesystem_operations": {},
    "machines": {"bnl": {
        "iriapi_group": "bnl-lqcd",
        "iriapi_resource_name": "BNL LQCD Cluster",
        "iriapi_resource_id": "acdfd1a5-d4bd-5df0-8e1e-ddbbd6dce42b",
        "mounted_filesystems": ["bnl_local"],
    }},
    "filesystems": {"bnl_local": {
        "storage_resource_paths": [{"filesystem_roots": ["/"], "resource_name": "local"}],
    }},
})

open("/tmp/bnl_pat.json", "w").write(json.dumps(
    {"project": "local", "description": "d", "token_id": "t", "token": "12345"}))
setupImplementationClient("bnl", "/tmp/bnl_pat.json", "amsc_pat")

RUN = "/tmp/bnl_run_remote"
remoteMkdir("bnl", RUN, allow_unsafe=True); print("MKDIR ok")
jid = executeJob("bnl", "/bin/bash", ["-lc", "hostname; echo hi-from-remote-via-IRI"],
                 nodes=1, ranks_per_node=1, gpus_per_rank=1, time=600,
                 queue="debug", account="local", job_run_dir=RUN, allow_unsafe=True)
print("SUBMIT jobid:", jid)
for _ in range(8):
    st = getJobState("bnl", jid); print("  state:", st)
    if st in ("completed", "failed", "canceled"): break
    time.sleep(2)
print("LS:", remoteLs("bnl", RUN))
print("(on quadro: cat", RUN + "/run.log  -> expect 'hi-from-remote-via-IRI')")
