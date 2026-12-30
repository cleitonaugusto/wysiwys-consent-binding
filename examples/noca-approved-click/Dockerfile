FROM python:3.12-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends xvfb openbox xdotool python3-gi gir1.2-gtk-3.0 openssl && rm -rf /var/lib/apt/lists/*
COPY --from=noca controllers/computer_controller/requirements.txt /tmp/req.txt
RUN python -m venv /venv && /venv/bin/pip install -q -r /tmp/req.txt
COPY --from=noca controllers /app/controllers
COPY fixture.py experiment.py run.sh /exp/
CMD ["bash", "/exp/run.sh"]
