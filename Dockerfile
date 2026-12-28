# The official Kestra image without plugins, pinned to a release. The wrapper adds what Railway
# needs: the plugins, Python and Node most flows use (there is no Docker on Railway, so scripts
# run inside this container), a sign-in that exists before the port opens, memory sized from the
# plan, and a page that says what to fix instead of a crash loop.
FROM node:26.15.1-bookworm-slim AS node

# The full image is a 4.5 GB download, this one 0.3 GB.
FROM kestra/kestra:v2.1.2-no-plugins

USER root

RUN set -eux; \
	apt-get update; \
	apt-get install -y --no-install-recommends tini python3 python3-venv python3-psycopg2 git jq unzip libatomic1; \
	rm -rf /var/lib/apt/lists/*

COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY --from=node /usr/local/lib/node_modules/npm /usr/local/lib/node_modules/npm

# As in Kestra's full image: its Python client, in the environment that is first on the PATH.
RUN set -eux; \
	ln -s ../lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm; \
	ln -s ../lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx; \
	su kestra -s /bin/sh -c 'uv venv --seed --python /usr/bin/python3 /app/.venv && PURE_PYTHON=1 uv pip install --no-cache --python /app/.venv/bin/python kestra==2.1.0 requests'; \
	node --version; npm --version; /app/.venv/bin/python -c 'import kestra, requests'

COPY railway/plugins.txt /usr/local/share/railway/plugins.txt
RUN set -eux; \
	/app/kestra plugins install --plugins /app/plugins $(grep -v '^#' /usr/local/share/railway/plugins.txt); \
	test "$(ls /app/plugins/*.jar | wc -l)" = "$(grep -vc '^#' /usr/local/share/railway/plugins.txt)"; \
	chown kestra:kestra /app/plugins/*.jar; \
	rm -rf /root/.m2 /tmp/*

COPY railway/ /usr/local/share/railway/
COPY --chmod=0755 railway/railway-entrypoint railway/railway-notice /usr/local/bin/
RUN bash -n /usr/local/bin/railway-entrypoint && /usr/bin/python3 -I -c 'import psycopg2' && /usr/bin/python3 -I -m py_compile /usr/local/share/railway/*.py && rm -rf /usr/local/share/railway/__pycache__

ENV KESTRA_VERSION=2.1.2

ENTRYPOINT ["tini", "--", "railway-entrypoint"]
CMD []
