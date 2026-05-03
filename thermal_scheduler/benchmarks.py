from __future__ import annotations

from .models import Instruction, Workload


def build_benchmark_suite() -> list[Workload]:
    return [
        build_thermal_guardband_workload(),
        build_warmup_window_workload(),
        build_matrix_tile_workload(),
        build_reduction_tree_workload(),
        build_sort_network_workload(),
    ]


def build_thermal_guardband_workload() -> Workload:
    instructions = [
        Instruction("hot0", "DIV", 7),
        Instruction("hot1", "DIV", 7),
        Instruction("hot2", "DIV", 7),
        Instruction("hot3", "DIV", 7),
        Instruction("cool0", "ADD", 1),
        Instruction("cool1", "ADD", 1),
        Instruction("cool2", "ADD", 1),
        Instruction("cool3", "ADD", 1),
        Instruction("mix0", "MUL", 4, ("hot0", "cool0")),
        Instruction("mix1", "MUL", 4, ("hot1", "cool1")),
        Instruction("mix2", "MUL", 4, ("hot2", "cool2")),
        Instruction("mix3", "MUL", 4, ("hot3", "cool3")),
        Instruction("join0", "ADD", 1, ("mix0", "mix1")),
        Instruction("join1", "ADD", 1, ("mix2", "mix3")),
        Instruction("store", "STORE", 1, ("join0", "join1")),
    ]
    return Workload(
        name="thermal_guardband",
        description="A deliberately hot ready-set that exposes the difference between latency-first and thermal-first selection.",
        instructions=instructions,
    )


def build_warmup_window_workload() -> Workload:
    instructions = [
        Instruction("load_a", "LOAD", 2),
        Instruction("load_b", "LOAD", 2),
        Instruction("load_c", "LOAD", 2),
        Instruction("mul_0", "MUL", 4, ("load_a", "load_b")),
        Instruction("add_0", "ADD", 1, ("load_c",)),
        Instruction("div_0", "DIV", 6, ("mul_0",)),
        Instruction("mul_1", "MUL", 4, ("load_b", "load_c")),
        Instruction("add_1", "ADD", 1, ("add_0",)),
        Instruction("mix_0", "ADD", 1, ("div_0", "add_1")),
        Instruction("mix_1", "SUB", 1, ("mul_1", "add_0")),
        Instruction("final_mul", "MUL", 4, ("mix_0", "mix_1")),
        Instruction("store", "STORE", 1, ("final_mul",)),
    ]
    return Workload(
        name="warmup_window",
        description="Short mixed arithmetic block with enough parallelism to show warmup versus throttling.",
        instructions=instructions,
    )


def build_matrix_tile_workload() -> Workload:
    instructions: list[Instruction] = []
    previous_acc0 = None
    previous_acc1 = None
    for index in range(4):
        load_a = f"load_a_{index}"
        load_b0 = f"load_b0_{index}"
        load_b1 = f"load_b1_{index}"
        mul0 = f"mul0_{index}"
        mul1 = f"mul1_{index}"
        acc0 = f"acc0_{index}"
        acc1 = f"acc1_{index}"

        instructions.extend(
            [
                Instruction(load_a, "LOAD", 2),
                Instruction(load_b0, "LOAD", 2),
                Instruction(load_b1, "LOAD", 2),
                Instruction(mul0, "MUL", 4, (load_a, load_b0)),
                Instruction(mul1, "MUL", 4, (load_a, load_b1)),
            ]
        )

        deps0 = (mul0,) if previous_acc0 is None else (previous_acc0, mul0)
        deps1 = (mul1,) if previous_acc1 is None else (previous_acc1, mul1)
        instructions.extend(
            [
                Instruction(acc0, "FMA", 4, deps0),
                Instruction(acc1, "FMA", 4, deps1),
            ]
        )
        previous_acc0 = acc0
        previous_acc1 = acc1

    instructions.extend(
        [
            Instruction("sum_rows", "ADD", 1, (previous_acc0, previous_acc1)),
            Instruction("store_out", "STORE", 1, ("sum_rows",)),
        ]
    )

    return Workload(
        name="matrix_tile",
        description="A tiny unrolled matrix-tile kernel with two accumulation lanes.",
        instructions=instructions,
    )


def build_reduction_tree_workload() -> Workload:
    instructions: list[Instruction] = []
    leaves = []
    for index in range(8):
        load_name = f"load_{index}"
        instructions.append(Instruction(load_name, "LOAD", 2))
        leaves.append(load_name)

    level = 0
    current = leaves
    while len(current) > 1:
        next_level = []
        for index in range(0, len(current), 2):
            left = current[index]
            right = current[index + 1]
            add_name = f"reduce_{level}_{index // 2}"
            instructions.append(Instruction(add_name, "ADD", 1, (left, right)))
            next_level.append(add_name)
        current = next_level
        level += 1

    instructions.append(Instruction("store_sum", "STORE", 1, (current[0],)))
    return Workload(
        name="reduction_tree",
        description="Balanced reduction tree where thermal control mainly matters during load and merge bursts.",
        instructions=instructions,
    )


def build_sort_network_workload() -> Workload:
    instructions: list[Instruction] = []
    values = []
    for index in range(8):
        name = f"load_v{index}"
        instructions.append(Instruction(name, "LOAD", 2))
        values.append(name)

    comparators = [
        [(0, 1), (2, 3), (4, 5), (6, 7)],
        [(0, 2), (1, 3), (4, 6), (5, 7)],
        [(1, 2), (5, 6), (0, 4), (3, 7)],
        [(1, 5), (2, 6)],
        [(1, 4), (3, 6)],
        [(2, 4), (3, 5)],
        [(3, 4)],
    ]

    stage_outputs = values[:]
    for stage_index, stage in enumerate(comparators):
        next_outputs = stage_outputs[:]
        for pair_index, (left_index, right_index) in enumerate(stage):
            left_input = stage_outputs[left_index]
            right_input = stage_outputs[right_index]
            compare_name = f"cmp_{stage_index}_{pair_index}"
            swap_name = f"swap_{stage_index}_{pair_index}"
            low_name = f"low_{stage_index}_{pair_index}"
            high_name = f"high_{stage_index}_{pair_index}"
            instructions.extend(
                [
                    Instruction(compare_name, "CMP", 1, (left_input, right_input)),
                    Instruction(swap_name, "MINMAX", 2, (compare_name,)),
                    Instruction(low_name, "SELECT", 1, (swap_name,)),
                    Instruction(high_name, "SELECT", 1, (swap_name,)),
                ]
            )
            next_outputs[left_index] = low_name
            next_outputs[right_index] = high_name
        stage_outputs = next_outputs

    for index, value in enumerate(stage_outputs):
        instructions.append(Instruction(f"store_{index}", "STORE", 1, (value,)))

    return Workload(
        name="sort_network",
        description="Comparator-heavy workload with repeated low-to-medium power stages.",
        instructions=instructions,
    )
