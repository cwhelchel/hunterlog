import os
import shutil

from setuptools import setup

# try and clear out this install_requires getting injected
from py2app.build_app import py2app as _py2app


class py2app(_py2app):
    def finalize_options(self):
        self.distribution.install_requires = []
        super().finalize_options()


# def tree(src):
#     return [(root, map(lambda f: os.path.join(root, f), files))
#             for (root, dirs, files) in os.walk(os.path.normpath(src))]

def collect_tree(src_dir, dest_prefix=None):
    if dest_prefix is None:
        dest_prefix = os.path.basename(os.path.normpath(src_dir))
    data_files = []
    for root, _, files in os.walk(os.path.normpath(src_dir)):
        valid_files = [
            os.path.join(root, f)
            for f in files
            if not f.startswith('.')  # Skip hidden files like .DS_Store
        ]
        if valid_files:
            rel_path = os.path.relpath(root, src_dir)
            target_dir = dest_prefix if rel_path == '.' else os.path.join(
                dest_prefix, rel_path)
            data_files.append((target_dir, valid_files))
    return data_files


if os.path.exists('build'):
    shutil.rmtree('build')

if os.path.exists('dist/index.app'):
    shutil.rmtree('dist/index.app')

ENTRY_POINT = ['src/index.py']

# pull all the files from data/ dir. really only need continents.json,
# sota_associations.json, wwbota_continents.json [cmw]
HL_DATA = [('', ['data'])]

DATA_FILES = collect_tree('gui') + \
    collect_tree('src/mobile/templates', 'src/mobile/templates') + \
    collect_tree('src/mobile/static', 'src/mobile/static')

OPTIONS = {
    'argv_emulation': False,
    'strip': False,
    'iconfile': 'src/assets/logo.icns',
    'includes': ['charset_normalizer.md__mypyc'],
    'excludes': ['setuptools'],
    'packages': ['WebKit', 'Foundation', 'webview', 'objc'],
    'plist': {
        'NSRequiresAquaSystemAppearance': False
    },
    'resources': DATA_FILES,
    #  GH action error. cant code sign these libs so exclude them (testing)
    'dylib_excludes': [
        "/Library/Frameworks/Python.framework/Versions/3.14/Frameworks/Tcl.framework",
        "/Library/Frameworks/Python.framework/Versions/3.14/Frameworks/Tk.framework",
    ],
}

setup(
    app=ENTRY_POINT,
    install_requires=[],  # Overrides any found pyproject.toml dependencies
    data_files=HL_DATA,
    name='Hunterlog',
    options={'py2app': OPTIONS},
)
