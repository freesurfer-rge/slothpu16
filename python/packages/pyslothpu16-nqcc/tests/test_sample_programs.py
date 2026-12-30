import pathlib
import subprocess
import tempfile

import pytest
from pyslothpu16_emulator import SlothPU16
from pyslothpu16_nqcc import main as nqcc_main

MAX_STEPS = 500


@pytest.mark.parametrize("v1", [0, 2, 12])
def test_simple_return(v1: int, sample_program_dir: pathlib.Path) -> None:
    source_file = sample_program_dir / "simple_return.c"
    assert source_file.exists(), f"Not found: {source_file}"

    preproc_defines = [f"V1={v1}"]

    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = pathlib.Path(tmp_dir)
        output_file = nqcc_main(
            target=source_file, working_dir=tmp_path, preprocessor_defines=preproc_defines
        )

        emu = SlothPU16(asm_file=output_file)
        for _i in range(MAX_STEPS):
            emu.advance()
            if emu.halted:
                break
        assert _i < MAX_STEPS - 1, f"Program did not halt after {MAX_STEPS} steps"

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
