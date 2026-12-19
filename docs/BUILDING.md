# BUILDING

Hunterlog uses [pywebview](https://pywebview.flowrl.com/) to display a single
page web application and this project was started from their 
[pywebview-react-boilerplate](https://github.com/r0x0r/pywebview-react-boilerplate)
project. Note: the parcel bundler version that it calls out had issues with the
map component I wanted to use so this uses a newer parcel version.

The web application frontend is built using React Typescript and the [MUI React](https://mui.com/) component library. It also uses leaflet and react-leaflet for
the mapping component and dayjs for datetime stuff.

The backend is written in Python and has its dependencies called out in 
`pyproject.toml`. The big ones being: marshmallow, marshmallow-sqlalchemy,
SqlAlchemy, adif-io, and alembic. 

Not listed anywhere but worth noting: is that this includes python rig CAT control
written for the [Augratin](https://github.com/mbridak/augratin) project with
some major modifications. Also the pywsjtx project has some code included in Hunterlog. 

For Linux, the GTK dependencies for pywebview need to be installed. Currently
this is tested on Ubuntu 22.04.4 and 24.04


## Requirements

- Python 3.14.10 
  - may work with some older or newer versions - this started on 3.9
- Node v22.21.1 (or later maybe)
- uv 0.14.0 (or later maybe)

For Linux there are various GTK and QT5 dependencies that must be installed system wide. These should
be handled by the npm run init. But worth noting if they don't install you may need to see `package.json`
to see if you can source updated versions.

## Getting Started

Install Python, Node.js and uv. I won't go over installing Python or Node.js but
below is the install for `uv`.

Hunterlog now use `uv` for managing python packages as opposed to updating a `requirements.txt` for pip directly.
So make sure its installed on your system before beginning. 

macOS and Linux:

    curl -LsSf https://astral.sh/uv/install.sh | sh

Windows:

    powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"

## Installing dependencies

Run this command to get started running the source:

``` bash
npm run init
```

This will install the Node.js requirements via `npm` and the Python requirements 
via `uv sync`

This will Node dependencies, create a Python virtual environment, install Python requirements. 
Alternatively you can perform these steps manually then proceed to running:

``` bash
npm install
uv sync
```

On Linux systems, installation makes educated guesses. If you run KDE, QT dependencies are installed, otherwise GTK is chosen. `apt` is used for installing GTK dependencies. In case you are running a non apt-based system, you will have to install GTK dependencies manually. See [pywebview installation](https://pywebview.flowrl.com/guide/installation.html) for details.

## Running from Source

You can launch the application after doing the Installation by using this command

``` bash
npm run start
```

You should see the Hunterlog window appear. Or you may see it crash. 50-50 shot.

## Filesystem and Hunterlog

In the past Hunterlog kept all its files in one place with the executable. This
was nice for portability but made it hard to upgrade for hams who aren't computer
savvy. Installers were added and it necessitated the need to use the `platformdirs`
library to manage access to files. 

Here's where you can find most stuff now:

User data directory (where your `spots.db`, `data/hunter.adi` and all other important things live):

|OS|Path|
|---|---|
|Win|`C:\Users\<you>\AppData\Local\hunterlog`|
|Linux|`/home/<you>/.local/share/hunterlog`|
|macOS|`/Users/<you>/Library/Application Support/MyApp`|

User log directory (where `index.log` lives - very important to development):
OS|Path|
|---|---|
|Win|`C:\Users\<you>\AppData\Local\hunterlog\Logs`|
|Linux|`/home/<you>/.local/state/hunterlog/log`|
|macOS|`/Users/<you>/Library/Logs/hunterlog`

Installation directory (where `hunterlog.exe` lives). This is not dictated by `platformdirs` but
instead based off the packaging scripts in `install/`
|OS|Path|
|---|---|
|Win|default: `C:\Users\<you>\AppData\Local\Programs\hunterlog\`|
|Linux|stub scrip: `/usr/bin/hunterlog` bin: `/opt/hunterlog/`  |
|macOS|no installer for mac

## Dev Dependencies

> *Note:* Alembic isn't truly a dev dependency. It's included in final build to perform upgrades on the users spots.db file

Alembic is used to modify and track changes to the sqlite db schema for the main
database. See the following section for how to make changes to the schema in a 
way that will work with a users current database.

Flake8 and autopep8 are used in vscode for python linting.

pyinstaller and py2app are used to package the source into an executable file.

## Modifying the database

Hunterlog uses [alembic](https://alembic.sqlalchemy.org/en/latest/) to track the schema of the `spots.db` sqlite database. If 
you want to modify a table to add a column or some other schema modification, follow these steps

- Create a revision (with a message) ```alembic revision -m 'add spot source'```
- this will create a Python file under /src/alembic_src/versions/
- open this file to modify `upgrade` and `downgrade`
  - this file is where you make your desired changes
- copy the value of `revision` string (it'll be like `fd67dfff009a`)
- paste this value into `db.py` as the value for `VER_FROM_ALEMBIC`
- run Hunterlog as normal (npm run start)
- add changes to the correct model file in /src/db/models

You can see where it upgraded the db in index.log

```
2024-09-23 17:05:39,097 = INFO    [upgrades]: upgrading to head
2024-09-23 17:05:39,100 = INFO    [alembic.runtime.migration]: Context impl SQLiteImpl.
2024-09-23 17:05:39,101 = INFO    [alembic.runtime.migration]: Will assume non-transactional DDL.
2024-09-23 17:05:39,201 = INFO    [alembic.runtime.migration]: Running upgrade f01009b22b92 -> fd67dfff009a, add spot source
2024-09-23 17:05:39,213 = DEBUG   [alembic.runtime.migration]: update f01009b22b92 to fd67dfff009a
2024-09-23 17:05:39,236 = DEBUG   [api]: init CAT...
```


## Building an executable and Packaging Installers

Run the following command to build an executable file (exe on windows). The output
binary will be produced in the `dist` directory along with some data files that are 
moved over.

``` bash
npm run build
```

On linux, you may have to `chmod +x` the hunterlog binary before launching it.

### Build a Windows Installer

To build the Windows installer you need the [Nullsoft Scriptable Install System](https://nsis.sourceforge.io/Main_Page) 
installd on your system. You can then open the NSIS Compiler gui and find the `install/win/win.nsi` file and 
compile the installer.

### Build a Debian package

On an `amd64` Debian-based Linux system, build the Linux executable first, then
package the contents of `dist/`:

``` bash
npm run build
bash packaging/build-deb.sh
```

The script requires `dpkg-deb` and an executable `dist/hunterlog` Linux build.
It creates `dist/hunterlog_<version>_amd64.deb`. The package installs the
application under `/opt/hunterlog` and provides a desktop entry and
`/usr/bin/hunterlog` launcher. The launcher stores the database and logs under
`${XDG_DATA_HOME:-~/.local/share}/hunterlog`.
