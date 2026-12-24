# What jiku is

This is a draft until the first feature is built.

jiku reads JSON and changes, selects and prints parts of it, with the language of [jq](https://jqlang.org). It is for people and scripts that use jq today.

## What it does

The filters that are used most: fields, indexes, pipes, `map`, `select`, objects and arrays that are built, and jq's options for reading and printing. For these it prints the same bytes as jq.

## What it does not do

Regular expressions with lookahead or backreferences. The library of Saru leaves them out, because their time can grow without bound.

## What is to be proved

Whatever the input and the filter, jiku never reads outside of its data, and a filter without recursion ends.
