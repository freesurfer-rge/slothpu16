# A Not-Quite-C-Compiler for slothpu16

This directory contains a C compiler, based on [`nqcc`](https://www.github.com/freesurfer-rge/nqcc/) (itself being an implementation of Nora Sandler's [Writing a C Compiler](https://nostarch.com/writing-c-compiler) - hereafter 'the book'). This is not a full implementation of C, but a minimal subset. It uses the front end of `nqcc`, up to and including the Tacky generation. Since there is no separate 'assembler' for SlothPU16, we also have to remove the labels which appear in output from `nqcc` itself.

At the time of writing, only Part I of the book has been implemented in `nqcc`. We will make the further tweak of treating all `int` (the only supported datatype) variables as `unsigned int`, since SlothPU16 has no signed instructions.

## Calling Convention & Stack

SlothPU16 does not have any special registers beyond the program counter and the instruction register. Nor are there any special instructions, such as `pushq`, `popq` or `ret` to help with managing the stack. We shall use the following conventions:

- R13 will hold function return values
- R14 will hold the _stack pointer_ - that is, it points to the top of the stack. On function entry, the value of the two bytes beginning at this address are the return address of the current function.
- R15 will hold the _base pointer_ - the base of the stack. The value of the two bytes beginning at this address is the base pointer for the caller's stack frame

This is patterned after x86 calling conventions, as described in the book (and also [other places](https://cs.brown.edu/courses/csci0300/2022/notes/l10.html)).

## Memory Layout

In general, a full program will consist of:

- A preamble
    - Set up any globals (eventually)
    - Set R14 to 65532 (i.e. the top of the stack is at the far end of memory - 2)
    - Set R15 to 65534 (i.e. the stack base is at the far end of memory)
    - Set memory location 65532 to point to the final halt instruction (see below)
- A call to `main()`
    - Will need two separate SET calls to build the full address
    - Will use BRANCHZERO for the actual call
- A halt instruction (pointed to by memory location 65534)
- The code for each function in turn