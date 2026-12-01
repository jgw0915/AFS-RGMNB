"""Conservative admission estimates for sparse CPU experiments."""
import shutil

MIB = 2**20


def estimate_bytes(*, classes, features, particles, groups, search_rows,
                   source_bytes=0, controls=True, feature_rounds=1, candidates=4):
    population = 8 * classes * (1 + features) * particles
    model = 8 * classes * (1 + features)
    # Five live populations at a transition, plus margin for masks, temporaries,
    # copying, block arithmetic and Python objects. Model checkpoint JSON is
    # transient and included in the per-model headroom.
    return (384*MIB + 5*source_bytes + 10*population + 4*8*classes*search_rows
            + (8 if controls else 4)*groups*model + 64*model
            + 160*feature_rounds*groups*candidates)


def admit(required, *, workers, limit, directory, free_disk=256*MIB,
          available=None, disk=None):
    if available is None:
        import psutil
        available = psutil.virtual_memory().available
    disk = shutil.disk_usage(directory).free if disk is None else disk
    if disk < free_disk:
        raise MemoryError("Insufficient free disk for atomic checkpoints")
    if required*workers > min(limit, max(0, available-512*MIB)):
        raise MemoryError(f"Admission refused: {required*workers/MIB:.0f} MiB requested, "
                          f"{available/MIB:.0f} MiB available, {limit/MIB:.0f} MiB limit")
