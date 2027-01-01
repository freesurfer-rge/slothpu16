import pathlib
import subprocess
import tempfile

import pytest
from pyslothpu16_emulator import SlothPU16
from pyslothpu16_nqcc import main as nqcc_main


def compare_to_gcc(source_file: pathlib.Path, preproc_defines: list[str], *, max_steps: int):
    assert source_file.exists(), f"Not found: {source_file}"
    assert max_steps > 0

    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = pathlib.Path(tmp_dir)
        output_file = nqcc_main(
            target=source_file, working_dir=tmp_path, preprocessor_defines=preproc_defines
        )

        emu = SlothPU16(asm_file=output_file)
        for _i in range(max_steps):
            emu.advance()
            if emu.halted:
                break
        assert _i < max_steps - 1, f"Program did not halt after {max_steps} steps"

        # Main will return in register 13
        emu_return = emu.registers[13]

        # Now use gcc
        gcc_executable = "a.out"
        gcc_executable_path = tmp_path / gcc_executable
        compile_cmd = ["gcc", "-o", gcc_executable_path, source_file]
        for pp_def in preproc_defines:
            compile_cmd.append("-D")
            compile_cmd.append(pp_def)
        subprocess.run(compile_cmd, check=True, timeout=5)
        gcc_exec = subprocess.run([str(gcc_executable_path)], timeout=5)

        assert emu_return == gcc_exec.returncode
    output_file.unlink()


@pytest.mark.parametrize("v1", [0, 2, 12])
def test_simple_return(v1: int, sample_program_dir: pathlib.Path) -> None:
    source_file = sample_program_dir / "simple_return.c"
    assert source_file.exists(), f"Not found: {source_file}"

    preproc_defines = [f"V1={v1}"]

    compare_to_gcc(source_file, preproc_defines, max_steps=50)


@pytest.mark.parametrize("v1", [12])
@pytest.mark.parametrize("v2", [0])
@pytest.mark.parametrize("op", ["+"])
def test_binary_op_return(v1: int, v2: int, op: str, sample_program_dir: pathlib.Path) -> None:
    source_file = sample_program_dir / "binary_op_return.c"
    assert source_file.exists(), f"Not found: {source_file}"

    preproc_defines = [f"V1={v1}", f"V2={v2}", f"OP={op}"]

    compare_to_gcc(source_file, preproc_defines, max_steps=100)
