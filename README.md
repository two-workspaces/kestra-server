# Deploy and Host Kestra on Railway

[![Deploy on Railway](https://railway.com/button.svg)](https://railway.com/deploy/kestra-server?referralCode=sLjDXb&utm_medium=integration&utm_source=button&utm_campaign=kestra-server)

[Kestra](https://github.com/kestra-io/kestra) is an open-source platform for running workflows. You describe a flow in YAML, in the browser or through the API, and Kestra runs it on a schedule, on a webhook or by hand, with retries, logs and output files. This template runs the official image, pinned to release 2.1.3, with its own Postgres.

## About Hosting Kestra

- **Nobody else can claim it.** Your account exists before the site opens, with a generated password. Flows and execution data require sign-in. The UI assets, API documentation, login status and health check are public. A webhook key lets its holder start that flow.
- **Scripts run out of the box.** Shell, Python 3.12 and Node 26 are in the image, so script tasks need no Docker.
- **Plugins install themselves.** The image has plugins for scripts, Postgres, MySQL, Git, S3-compatible storage, Slack, email, Discord, Telegram, OpenAI and Anthropic. Kestra can download additional plugins as you save a flow and keeps them on the volume.
- **Plan for retries.** During a redeploy, running tasks get 60 seconds to finish. Kestra can retry an interrupted task from the beginning. Make writes safe to repeat.
- **Your data stays.** Flows, executions and logs are in Postgres, and output files and downloaded plugins are on Kestra's own volume. Postgres is reachable only inside the project.
- **A clear page instead of a crash loop.** If a variable is wrong, the volume is missing or Postgres doesn't answer, the domain says what to fix.

## Common Use Cases

- Scheduled jobs that need retries, logs and a history, instead of cron
- Moving and transforming data between APIs, files and databases
- Python, Node and shell scripts chained together, with files passed from one to the next
- Reacting to webhooks from other services

## Dependencies for Kestra Hosting

- Postgres 18 (included)
- At least 1 GB for the Kestra service. The Free plan shows a memory notice. For ongoing workloads, use Hobby or higher.

### Deployment Dependencies

- [Kestra on GitHub](https://github.com/kestra-io/kestra)
- [Kestra documentation](https://kestra.io/docs)
- [Template source on GitHub](https://github.com/two-workspaces/kestra-server)

### Implementation Details

**Sign in.** When the deploy is done, open the Kestra service's domain and sign in with `ADMIN_EMAIL` and `ADMIN_PASSWORD` from the service's **Variables** tab. Change the variable and redeploy to rotate the password. The open-source edition has this one account.

**Script tasks need one extra line.** Kestra normally runs each script in a Docker container, and Railway has no Docker. Tell script tasks to run as a process inside the service:

```yaml
id: hello
namespace: company.team
tasks:
  - id: python
    type: io.kestra.plugin.scripts.python.Script
    taskRunner:
      type: io.kestra.plugin.core.runner.Process
    script: print("Hello from Railway")
```

New flows start with a small example that has these lines. Use **Publish** in the menu next to **Save draft**: schedules and webhooks run only for published flows. Without the `taskRunner` lines a script task fails with an error about Docker. This also applies to examples you copy from Kestra's website. `containerImage` has no effect here, and tasks from the Docker plugin don't work.

**Python packages.** `requests` and `kestra` are installed. For others, list them in the task, for example `dependencies: [pandas, kestra]`. Kestra installs them for that task and keeps them for the next run.

**Webhooks.** Give a flow a [webhook trigger](https://kestra.io/docs/workflow-components/triggers/webhook-trigger) with a long random key. Its address is `https://your-domain/api/v1/main/executions/webhook/NAMESPACE/FLOW/KEY`. Whoever has the key can start the flow, so treat it like a password. While the service redeploys, for about one to two minutes, calls get an error, so have the sender retry.

**Secrets.** Add a variable named `SECRET_` and a name, with the value in base64, such as `SECRET_API_TOKEN`. Flows read it as `{{ secret('API_TOKEN') }}`. To encode a value, run `printf '%s' 'the value' | base64 -w0`. Variables prefixed with `ENV_` are plain text. For example, `ENV_REGION` becomes `{{ envs.region }}`.

**Who can do what.** Anyone who can edit flows can run any code inside the service, so share the password only with people you trust with that.

**What leaves your server.** Kestra normally reports usage numbers to its makers, and with them your sign-in email. That is off here, and `USAGE_REPORTS=true` turns it on. The AI Copilot in the editor works without a key by sending your prompt and flow to Kestra's own service, only when you use it. To switch it off, put this in `KESTRA_CONFIGURATION`:

```yaml
kestra:
  ai:
    free-tier:
      enabled: false
```

Any other [Kestra setting](https://kestra.io/docs/configuration) can go in `KESTRA_CONFIGURATION` the same way.

**Custom domain.** Add it to the Kestra service, set `KESTRA_URL` to it, such as `https://flows.example.com`, and redeploy.

**Keep the key.** Save a copy of `ENCRYPTION_KEY`. With a new one, stored secret inputs and outputs can't be read.

**Backups.** Use [volume backups](https://docs.railway.com/volumes/backups) for both volumes. Take one before an update. Kestra can't go back to an older version once the database is upgraded.

**Updating from 2.1.2 or older.** Back up the volumes of both services first, because 2.1.2 won't start again on a database that 2.1.3 has updated. Then open the Kestra service's **Settings** > **Source**, set the image to `ghcr.io/two-workspaces/kestra-server:9cb44f0` and deploy. Do it soon: before 2.1.3, any service in the same Railway project could read the settings of running tasks, passwords included, from Kestra's management port without signing in. The port was never on the public address. If you run services there that you don't fully trust, also change the passwords and tokens your flows use. 2.1.3 fills in each expression only once, so an expression stored inside a variable, an HTTP header or a list you loop over needs `{{ render(vars.name) }}`. Webhook flows no longer see the caller's cookies.

**Old executions stay until you delete them.** To clean up on a schedule, use the [Purge tasks](https://kestra.io/docs/administrator-guide/purge) in a flow.

**Memory and cost.** With a 1 GB cap per service, a small test used about 0.46 GB for Kestra and 0.08 GB for Postgres. That works out to about $5.40 a month for RAM alone at [Railway's usage rates](https://docs.railway.com/pricing). A burst of 200 short executions took Kestra close to 1 GB. Allow more space for concurrent scripts or large datasets. CPU, storage and outbound traffic cost extra.

**Large jobs.** Scripts share the service's memory. The wrapper gives the system a hint to end a memory-hungry task before the scheduler. This cannot guarantee that Kestra will stay up. Lower `WORKER_THREADS` to run fewer tasks at once. The Java heap defaults to 384 MB on a 1 GB service. Increasing `JAVA_HEAP_MB` leaves less room for your scripts.

## Why Deploy Kestra on Railway?

Railway gives Kestra an HTTPS address for webhooks, keeps its database on a private network and redeploys without losing flows or their history. You pay for the memory, processor time and storage the two services use, not per execution.

This independent community template is maintained by Two Workspaces. The wrapper is MIT licensed. Kestra is licensed under the Apache License 2.0.
