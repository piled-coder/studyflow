"""Local-only HTTP server and JSON API."""
from __future__ import annotations
import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse
from .db import StudyFlowDB

STATIC_DIR=Path(__file__).parent/"static"

class Handler(BaseHTTPRequestHandler):
    db=StudyFlowDB()

    def send_payload(self,status,payload,content_type="application/json"):
        body=json.dumps(payload).encode() if content_type=="application/json" else payload
        self.send_response(status)
        self.send_header("Content-Type",f"{content_type}; charset=utf-8")
        self.send_header("Content-Length",str(len(body)))
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Cache-Control","no-store")
        self.end_headers()
        self.wfile.write(body)

    def read_body(self):
        try:
            length=int(self.headers.get("Content-Length","0"))
            if length>32000:
                raise ValueError("Request body is too large.")
            data=json.loads(self.rfile.read(length) or b"{}")
            if not isinstance(data,dict):
                raise ValueError("Expected a JSON object.")
            return data
        except (json.JSONDecodeError,UnicodeDecodeError):
            raise ValueError("Invalid JSON request.") from None

    def do_GET(self):
        path=urlparse(self.path).path
        if path=="/api/data":
            return self.send_payload(200,self.db.dashboard())
        if path in {"/","/index.html"}:
            try:
                body=(STATIC_DIR/"index.html").read_bytes()
            except OSError:
                return self.send_payload(500,{"error":"Interface file is missing."})
            return self.send_payload(200,body,"text/html")
        return self.send_payload(404,{"error":"Not found."})

    def do_POST(self):
        path=urlparse(self.path).path
        try:
            data=self.read_body()
            if path=="/api/subjects":
                item=self.db.add_subject(data.get("name",""),data.get("color","#64748b"))
            elif path=="/api/tasks":
                item=self.db.add_task(data.get("title",""),data.get("subject_id"),
                                      data.get("due_date"),data.get("priority","normal"))
            elif path=="/api/exams":
                item=self.db.add_exam(data.get("title",""),data.get("exam_date",""),
                                      data.get("subject_id"),data.get("notes",""))
            elif path=="/api/sessions":
                item=self.db.add_session(data.get("minutes",0),data.get("subject_id"),
                                         data.get("note",""),data.get("studied_on"))
            else:
                return self.send_payload(404,{"error":"Not found."})
            return self.send_payload(201,{"id":item})
        except ValueError as exc:
            return self.send_payload(400,{"error":str(exc)})
        except Exception as exc:
            if "UNIQUE constraint failed" in str(exc):
                return self.send_payload(409,{"error":"That subject already exists."})
            if "FOREIGN KEY constraint failed" in str(exc):
                return self.send_payload(400,{"error":"That subject could not be found."})
            return self.send_payload(400,{"error":"Could not save that item. Check the details."})

    def do_PATCH(self):
        parts=urlparse(self.path).path.strip("/").split("/")
        if len(parts)!=3 or parts[:2]!=["api","tasks"]:
            return self.send_payload(404,{"error":"Not found."})
        try:
            data=self.read_body()
            changed=self.db.complete_task(int(parts[2]),data.get("completed",True))
            return self.send_payload(200 if changed else 404,
                {"updated":True} if changed else {"error":"Task not found."})
        except (ValueError,TypeError):
            return self.send_payload(400,{"error":"Invalid task update."})

    def do_DELETE(self):
        parts=urlparse(self.path).path.strip("/").split("/")
        if len(parts)!=3 or parts[:2]!=["api","tasks"]:
            return self.send_payload(404,{"error":"Not found."})
        try:
            deleted=self.db.delete_task(int(parts[2]))
            return self.send_payload(200 if deleted else 404,
                {"deleted":True} if deleted else {"error":"Task not found."})
        except ValueError:
            return self.send_payload(400,{"error":"Invalid task ID."})

    def log_message(self,fmt,*args):
        print("[StudyFlow] "+(fmt % args))

def main():
    parser=argparse.ArgumentParser(description="Run your local StudyFlow planner.")
    parser.add_argument("--host",default="127.0.0.1",help="Local bind address.")
    parser.add_argument("--port",type=int,default=8000)
    args=parser.parse_args()
    if args.host not in {"127.0.0.1","localhost","::1"}:
        parser.error("StudyFlow is local-only. Use 127.0.0.1 or localhost.")
    server=ThreadingHTTPServer((args.host,args.port),Handler)
    print(f"StudyFlow is running at http://{args.host}:{args.port}")
    print("Data is stored locally. Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down StudyFlow...")
    finally:
        server.server_close()

if __name__=="__main__":
    main()
