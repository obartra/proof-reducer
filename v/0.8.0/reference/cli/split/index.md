# split

Cut the files that one module imports, without building the project.

## Usage

```sh
proof-reducer split ./project --module Foo.Main --patch ./split.patch
```

The patch is a proposal. Build the module after you apply it. [Follow the full workflow](https://obartra.github.io/proof-reducer/v/0.8.0/docs/large-projects/)

## project

Required · path · since v0.8.0

Local Lake checkout. Git URLs are not supported.

```sh
proof-reducer split ./project --module Foo.Main
```

## --module

Required · string · since v0.8.0

Module that holds the theorem you want.

```sh
proof-reducer split ./project --module Foo.Main
```

## --patch

Optional · path · since v0.8.0

Write a Git patch to a new file. Without it, the command only shows the savings.

Default

unset

```sh
proof-reducer split ./project --module Foo.Main --patch ./split.patch
```

## --name

Optional · string · since v0.8.0

Name of the new file under each connector. Change it if that file already exists.

Default

Core

```sh
proof-reducer split ./project --module Foo.Main --patch ./split.patch --name Small
```
