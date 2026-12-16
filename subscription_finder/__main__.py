"""python -m subscription_finder serve|address|find|demo|attack"""
import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    ap = argparse.ArgumentParser(prog="subscription_finder")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("serve", help="run the Fetch.ai chat agent")
    s.add_argument("--local", action="store_true", help="local endpoint instead of the Agentverse mailbox")
    sub.add_parser("address", help="print the agent address for SUBSCRIPTION_FINDER_SEED")
    f = sub.add_parser("find", help="find repeating charges in a statement file (needs ASI_ONE_API_KEY)")
    f.add_argument("file")
    f.add_argument("--json", action="store_true")
    d = sub.add_parser("demo", help="replay the recorded real run, no key needed")
    d.add_argument("--run", default=os.path.join(ROOT, "data", "run.json"))
    sub.add_parser("attack", help="try to make it report a charge that is not a subscription")
    a = ap.parse_args()
    if a.cmd == "serve":
        from .agent import build
        build(local=a.local).run()
    elif a.cmd == "address":
        from uagents.crypto import Identity
        print(Identity.from_seed(os.environ["SUBSCRIPTION_FINDER_SEED"], 0).address)
    elif a.cmd == "find":
        from . import core
        result = core.analyze(open(a.file, "rb").read())
        if a.json:
            print(json.dumps([x.as_dict() for x in result["findings"]], indent=1))
        else:
            print(core.reply(result, set()))
    elif a.cmd == "demo":
        from .demo import show
        show(json.load(open(a.run)))
    elif a.cmd == "attack":
        sys.path.insert(0, ROOT)
        from tests.attacks import run_all
        sys.exit(0 if run_all(verbose=True) else 1)


if __name__ == "__main__":
    main()
