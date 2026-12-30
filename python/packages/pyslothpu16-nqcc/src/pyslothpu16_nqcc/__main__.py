import argparse
import logging
import pathlib
import shutil

from nqcc.frontend import FrontEnd

from ._code_emission import emit_assembler
from ._invoke_gcc import preprocess_c_file
from .codegen import codegen_driver

_DESC = "A simple C compiler, based on that in Nora Sandler's book."

_DEFAULT_WORKING_DIR = "temp-nqcc"

_ASSEMBLY_EXTENSION = ".slothpu16"

_WORKING_DIR_DESC = f"""\
Directory to store intermediate files. By default
this will be '{_DEFAULT_WORKING_DIR}' in the same
directory as the target file. This directory will
be DELETED and recreated before any other tooling
runs.
"""

logging.basicConfig(level=logging.INFO)
_logger = logging.getLogger("nqcc")


def parse_args():
    parser = argparse.ArgumentParser(
        prog="pyslothpu-nqcc",
        description=_DESC,
        add_help=True,
    )

    preprocessor_group = parser.add_argument_group(title="Preprocessor arguments")
    preprocessor_group.add_argument(
        "-D",
        action="append",
        dest="define_list",
        default=[],
        help="Preprocessor macros (-D NAME or -D NAME=VALUE)."
        + " Repeat as many -D values as necessary",
    )

    parser.add_argument("--working-dir", type=pathlib.Path, required=False, help=_WORKING_DIR_DESC)
    parser.add_argument("target", type=pathlib.Path, help="Path to target C file")

    args = parser.parse_args()

    if not args.working_dir:
        args.working_dir = args.target.parent / _DEFAULT_WORKING_DIR

    return args


def main(
    *, target: pathlib.Path, working_dir: pathlib.Path, preprocessor_defines: list[str]
) -> pathlib.Path:
    assert target.exists(), f"Target {target} does not exist!"

    if working_dir.exists():
        _logger.warning("Deleting working directory %s", working_dir)
        shutil.rmtree(working_dir)
    working_dir.mkdir()

    _logger.info("Running preprocessor")
    preprocessed_file_path = preprocess_c_file(
        target, working_dir, macro_defines=preprocessor_defines
    )

    with open(preprocessed_file_path, "r") as f:
        c_source = f.read()

    fe = FrontEnd(c_source, working_dir=working_dir)

    _logger.info("Running lexer")
    fe.run_lexer()

    _logger.info("Running parser")
    fe.run_parser()

    _logger.info("Running semantic analysis")
    fe.run_semantic_analysis()

    _logger.info("Running tacking generation")
    fe.run_tacky_generation()

    _logger.info("Running code generation")
    asm_ast = codegen_driver(fe.tacky, fe.symbol_table, working_dir=working_dir)

    _logger.info("Emitting assembler")
    asm_path = target.with_suffix(_ASSEMBLY_EXTENSION)
    emit_assembler(asm_ast, fe.symbol_table, target_output=asm_path)
    return asm_path


def cli() -> None:
    args = parse_args()
    main(
        target=args.target, working_dir=args.working_dir, preprocessor_defines=args.define_list
    )


if __name__ == "__main__":
    cli()
