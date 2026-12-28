"""Steps for the Railway start script that are easier in Python. Run with `/usr/bin/python3 -I`:
the `python3` on the PATH is the one for flows.
  check   -> is Postgres there? 0 yes (prints the Kestra version that last used it, or "empty"),
             2 it refused the sign-in, 3 it doesn't answer
  config  -> writes Kestra's configuration from the service variables to the path given
Values reach Kestra in a file, not as arguments or variables, so scripts in flows don't get the
database password in their environment.
"""
import json
import os
import sys
from urllib.parse import urlsplit

env = os.environ.get
db = urlsplit(env("DATABASE_URL", ""))

# What the editor shows for a new flow. Kestra adds an id and a namespace itself.
FLOW_TEMPLATE = """\
tasks:
  - id: hello
    type: io.kestra.plugin.scripts.shell.Commands
    # Railway has no Docker, so every script task needs these two lines.
    taskRunner:
      type: io.kestra.plugin.core.runner.Process
    commands:
      - echo "Hello from Railway"
"""


def check():
    import psycopg2

    try:
        con = psycopg2.connect(host=db.hostname, port=db.port or 5432, user=db.username, password=db.password,
                               dbname=db.path.lstrip("/"), connect_timeout=5)
        with con, con.cursor() as cur:
            cur.execute("select to_regclass('public.settings') is not null")
            version = None
            if cur.fetchone()[0]:
                cur.execute("select value->>'value' from settings where key = 'instance.version'")
                version = cur.fetchone()
        print(version[0] if version and version[0] else "empty")
    except psycopg2.Error as e:
        lines = str(e).strip().splitlines() or ["no answer"]
        print(lines[-1].strip())
        refused = ("password authentication failed", "does not exist", "no pg_hba.conf entry", "permission denied")
        sys.exit(2 if any(r in str(e) for r in refused) else 3)


def config(path):
    reports = env("USAGE_REPORTS") == "true"
    port = int(env("PORT"))
    settings = {
        "micronaut": {"server": {"port": port, "netty": {"access-logger": {
            # Whoever knows a webhook's address can start its flow, so those stay out of the logs.
            "exclusions": ["/ui/.+", "/ping", "/health", "/health/.+", "/metrics", "/metrics/.+", "/prometheus(\\?.*)?",
                           ".*/executions/webhook/.*"]}}}},
        "endpoints": {"all": {"port": 8082 if port == 8081 else 8081}},
        "datasources": {"postgres": {
            "url": f"jdbc:postgresql://{db.hostname}:{db.port or 5432}/{db.path.lstrip('/')}",
            "driver-class-name": "org.postgresql.Driver",
            "username": db.username,
            "password": db.password,
            "maximum-pool-size": int(env("RAILWAY_DB_POOL")),
            "minimum-idle": 4,
        }},
        "kestra": {
            "url": env("KESTRA_URL"),
            "server": {
                "basic-auth": {"username": env("ADMIN_EMAIL"), "password": env("ADMIN_PASSWORD")},
                "termination-grace-period": env("RAILWAY_GRACE"),
                "standalone": {"running": {"timeout": "PT5M"}},
            },
            "encryption": {"secret-key": env("ENCRYPTION_KEY")},
            "repository": {"type": "postgres"},
            "queue": {"type": "postgres"},
            # Kestra asks Postgres for work 40 times a second until a minute after the last task,
            # and then twice a second. Slowing down sooner and further takes a third of the CPU an
            # idle instance uses; the first task after a pause starts about a second later.
            "jdbc": {"queues": {"poll-switch-interval": "5s", "max-poll-interval": "1s"}},
            "storage": {"type": "local", "local": {"base-path": "/data/storage"}},
            "plugins": {
                "management": {"localRepositoryPath": "/data/plugins"},
                # Saving a flow waits for the plugins it needs. The AI one is 330 MB.
                "auto-install": {"save-timeout": "PT3M"},
            },
            "tasks": {"tmp-dir": {"path": "/tmp/kestra-wd"}},
            "tutorial-flows": {"enabled": False},
            "flowTemplate": FLOW_TEMPLATE,
            "anonymous-usage-report": {"enabled": reports},
            "ui-anonymous-usage-report": {"enabled": reports},
        },
    }
    with open(path, "w") as f:
        json.dump(settings, f, indent=1)  # JSON is YAML


{"check": check, "config": config}[sys.argv[1]](*sys.argv[2:])
