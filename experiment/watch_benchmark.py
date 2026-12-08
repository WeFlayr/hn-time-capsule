"""Poll a running Weflayr benchmark every 5 minutes and stop it if its cost reaches a ceiling."""
import sys
import time
import uuid

from dotenv import load_dotenv
import weflayr
from weflayr.openapi.models import StopBenchmarkInput

load_dotenv(".env")
benchmark_uuid, ceiling = sys.argv[1], float(sys.argv[2])
client = weflayr.client()

while True:
    b = client.get_benchmark(benchmark_uuid=uuid.UUID(benchmark_uuid), reports=False).to_dict()
    cost = b.get("actual_cost") or 0.0
    print(f"{time.strftime('%H:%M:%S')} status={b['status']} cost=${cost:.2f} reserved=${b.get('credit_reserved') or 0:.2f} | {b.get('message')}", flush=True)
    if b["status"] not in ("running", "requested", "starting", "queued"):
        break
    if cost >= ceiling:
        r = client.stop_benchmark(body=StopBenchmarkInput.from_dict({"benchmark_uuid": benchmark_uuid})).to_dict()
        print(f"STOPPED at ${cost:.2f} (ceiling ${ceiling:.2f}): {r.get('status')} {r.get('message')}", flush=True)
        break
    time.sleep(300)
