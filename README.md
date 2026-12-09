# Subnet Calculator

![Python](https://img.shields.io/badge/python-3.12-blue)
![Flask](https://img.shields.io/badge/flask-3.0-lightgrey)
![Docker](https://img.shields.io/badge/docker-ready-2496ED)

A small web app that shows the details of an IPv4 network: the network address, netmask, broadcast address, first and last usable address, and how many hosts fit. It runs from **a single Docker container** and is configured **only with environment variables**.

![Screenshot of the Subnet Calculator](docs/screenshot_1.png)

## Quick start

You need [Docker](https://docs.docker.com/get-docker/). Then run two commands:

```bash
docker build -t subnet-calc .
docker run -d --rm --name subnet-calc -p 8000:8000 subnet-calc
```

Open **http://localhost:8000**. To stop it:

```bash
docker stop subnet-calc
```

Want to clone it first?

```bash
git clone https://github.com/atharvvchavan/subnet-calculator-docker.git
cd subnet-calculator-docker
```

## What it does

Type an address with a prefix and the app works out the rest. You can even type a host address, and it finds the network it belongs to.

| You type | Network | Usable hosts | First usable | Last usable |
|---|---|---|---|---|
| `192.168.1.0/24` | `192.168.1.0/24` | 254 | `192.168.1.1` | `192.168.1.254` |
| `192.168.1.37/24` | `192.168.1.0/24` | 254 | `192.168.1.1` | `192.168.1.254` |
| `172.16.5.9/20` | `172.16.0.0/20` | 4094 | `172.16.0.1` | `172.16.15.254` |
| `10.0.0.0/30` | `10.0.0.0/30` | 2 | `10.0.0.1` | `10.0.0.2` |

Special cases: a `/31` counts as 2 usable hosts (point-to-point links) and a `/32` counts as 1 (a single host).

## Configuration

All settings are environment variables. None are required.

| Variable | Default | What it does |
|---|---|---|
| `APP_NAME` | `Subnet Calculator` | The title shown on the page |
| `DEFAULT_CIDR` | `192.168.1.0/24` | The network shown when the page opens. If it is not a valid IPv4 network, the app refuses to start |
| `PORT` | `8000` | The port inside the container. If you change it, change `-p` to match |

Set them with `-e`:

```bash
docker run -d --rm --name subnet-calc -p 8000:8000 \
  -e APP_NAME="My Subnet Tool" \
  -e DEFAULT_CIDR=10.0.0.0/16 \
  subnet-calc
```

Or keep them in a file. Copy the example, edit it, and pass it in (write values **without quotes**):

```bash
cp .env.example .env
docker run -d --rm --name subnet-calc -p 8000:8000 --env-file .env subnet-calc
```

A bad value stops the container straight away with a clear message:

```text
$ docker run --rm -e DEFAULT_CIDR=banana subnet-calc
Config error: DEFAULT_CIDR 'banana' is not an IPv4 network like 10.0.0.0/24
```

## API

Besides the web page there is a small JSON endpoint:

```bash
curl -s "http://localhost:8000/api?cidr=192.168.1.37/24"
```

```json
{
  "broadcast": "192.168.1.255",
  "first_usable": "192.168.1.1",
  "last_usable": "192.168.1.254",
  "netmask": "255.255.255.0",
  "network": "192.168.1.0/24",
  "usable_hosts": 254
}
```

An invalid network returns HTTP `400` with an error message. If you leave out `cidr`, the app uses `DEFAULT_CIDR`.

## How it works

```text
  Browser or curl
        |
        |  GET /?cidr=10.0.0.0/24      GET /api?cidr=10.0.0.0/24
        v
  +-------------------------------------------+
  |  Docker container                         |
  |                                           |
  |  gunicorn  -->  Flask app (app.py)        |
  |                    |                      |
  |                    +--> Python's built-in |
  |                         "ipaddress"       |
  |                                           |
  |  Settings: APP_NAME, DEFAULT_CIDR, PORT   |
  +-------------------------------------------+
```

The maths uses Python's standard `ipaddress` module, so the only dependencies are Flask and gunicorn.

## Project structure

```text
.
├── app.py              # the whole application
├── requirements.txt    # pinned dependencies
├── Dockerfile          # builds the image
├── .dockerignore       # files kept out of the image
├── .env.example        # example settings (copy to .env)
├── .gitignore
└── README.md
```

## Dockerfile decisions

| Decision | Why |
|---|---|
| `python:3.12-slim` | A small official base image, with a pinned version so builds are repeatable |
| Install `requirements.txt` before copying the code | Docker reuses the cached install layer when only `app.py` changes |
| `PIP_ROOT_USER_ACTION=ignore`, `PIP_DISABLE_PIP_VERSION_CHECK=1` | Keeps the build output free of pip warnings |
| `USER 10001` (a numeric ID) | The app does not run as root, and tools like Kubernetes can verify that |
| gunicorn instead of `flask run` | Flask's built-in server is for development only |
| `--preload` | A wrong setting stops the container once with a clear message, instead of gunicorn restarting workers forever |
| `.env` in `.gitignore` and `.dockerignore` | Settings files never end up on GitHub or inside the image |

## Checking the Dockerfile

```bash
docker run --rm -i hadolint/hadolint < Dockerfile
docker build --check .
```

The first command is [hadolint](https://github.com/hadolint/hadolint), a Dockerfile linter. Printing nothing means no findings. The second is Docker's own build check (Docker 25 or newer).

## Troubleshooting

| Problem | Fix |
|---|---|
| `port is already allocated` | Something else uses port 8000. Run `docker ps`, then `docker stop NAME`, or use `-p 8001:8000` and open port 8001 |
| `The container name is already in use` | Run `docker rm -f subnet-calc` |
| The container exits at once | Run `docker run --rm subnet-calc` and read the last line. A `Config error:` line names the setting |
| My `-e` setting is ignored | All `-e` options must come **before** the image name |
| Quotes show up inside values with `--env-file` | Remove the quotes in `.env` |
| `curl` cuts the URL at `&` | Put the whole URL in double quotes |

## Possible improvements

- A `HEALTHCHECK` in the Dockerfile
- Automated tests and a CI pipeline (GitHub Actions with hadolint)
- IPv6 support
- Splitting a network into smaller subnets
- Image vulnerability scanning

## Why I built it

I built this to practise containerising an application: writing a clean Dockerfile, supplying configuration through environment variables, and documenting the build and run steps so anyone can start it in two commands. I picked subnet maths because it is the foundation of cloud networking (VPCs, subnets and CIDR blocks).

## Author

Atharv Chavan: [github.com/atharvvchavan](https://github.com/atharvvchavan)