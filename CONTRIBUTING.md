# Fix things

I don't know a lot about the python universe... I have to look up how to do little things in python, but I've been developing for quite a while. I'm creating this file because I'm going to write down how to do things as I figure it out... Maybe it'll be useful to someone else.

First things first... how do I run the damn tests?

## Environment setup

Make sure you have python and uv installed (however you do that on your system).

```console
$ uv venv .venv
$ uv pip install -e . -r requirements_test.txt colorlog --upgrade
```

### Running the tests

```console
$ uv run pytest
```
