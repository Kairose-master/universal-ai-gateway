"""이미지 복사 트리에서 빌더를 Dockerfile과 같은 환경으로 띄워 무인증 연결 응답을 기록한다(LIVE-P777~P779 재현용)."""
import argparse
import json
import secrets
import socket
import subprocess
import sys
import time
import http.client
def run(env_extra, label, root, python):
    s=socket.socket(); s.bind(("127.0.0.1",0)); port=s.getsockname()[1]; s.close()
    env={"HOME":"/tmp/h25","PATH":"/usr/bin:/bin","PYTHONPATH":root,"PYTHONDONTWRITEBYTECODE":"1","GATEWAY_MCP_HTTP_HOST":"127.0.0.1","BUILDER_PORT":str(port),"DEMO_MODE":"1","GATEWAY_SCENARIO":"S1","GATEWAY_SQLITE_PATH":f"/tmp/r25-gw-{port}.sqlite3",**env_extra}
    p=subprocess.Popen([python,"-m","deploy.builder_app"],cwd=root,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    t=time.time(); up=False
    while time.time()-t<25 and p.poll() is None:
        try:
            c=http.client.HTTPConnection("127.0.0.1",port,timeout=1); c.request("GET","/healthz"); r=c.getresponse(); r.read()
            if r.status==200: up=True;break
        except OSError: time.sleep(0.2)
    print(label,"up=",up,"exit=",p.poll())
    def post(body,hdr=None,path="/mcp"):
        c=http.client.HTTPConnection("127.0.0.1",port,timeout=5)
        h={"Content-Type":"application/json","Accept":"application/json, text/event-stream"}; h.update(hdr or {})
        c.request("POST",path,json.dumps(body),h); r=c.getresponse(); b=r.read().decode()
        return r.status,r.getheader("content-type"),r.getheader("mcp-session-id"),b
    if up:
        init={"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"probe","version":"1"}}}
        for name,body in (("initialize",init),("initialized",{"jsonrpc":"2.0","method":"notifications/initialized"}),("tools/list",{"jsonrpc":"2.0","id":2,"method":"tools/list"}),("tools/call",{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"gw.calendar.read","arguments":{}}})):
            st,ct,sid,b=post(body)
            extra=""
            if name=="tools/list":
                try: extra=f" tools={len(json.loads(b)['result']['tools'])}"
                except Exception: pass
            print(" ",name,st,ct,"sid=",bool(sid),b[:110].replace("\n"," "),extra)
    p.terminate()
    try: out=p.communicate(timeout=5)[0]
    except Exception: p.kill(); out=p.communicate()[0]
    print("  log tail:",out.strip().splitlines()[-3:] if out.strip() else "-")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, help="이미지 복사 트리 경로")
    parser.add_argument("--python", default=sys.executable, help="이미지와 같은 의존성을 가진 파이썬")
    parser.add_argument("--mode", choices=("absent", "token"), required=True,
                        help="absent는 토큰 표 없이, token은 임시 토큰 표로 띄운다")
    args = parser.parse_args(argv)
    if args.mode == "absent":
        run({}, "NO_TOKEN", args.root, args.python)
    else:
        table = json.dumps({a: secrets.token_urlsafe(40)
                            for a in ("owner-A", "owner-B", "owner-C", "orchestrator")})
        run({"GATEWAY_CONNECTION_TOKEN": table}, "WITH_TOKEN_NO_HEADER", args.root, args.python)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
