"""Conservative measured admission for stock replay tasks; no kernel cache."""
import math

def choose_workers(samples, observed_pipeline_peak, requested, limit_bytes=36*2**30):
    if not samples or any(type(x) is not int or x<=0 for x in samples):
        raise ValueError('stock replay needs positive measured one-worker footprint samples')
    # Each pilot measures the current owned tree, including the driver. Count
    # that overhead once per worker as a conservative projection. A historical
    # build/index peak is telemetry, not a measurement of one replay worker:
    # retaining it here needlessly serialized replay after memory was released.
    # Unmeasured modules can need more, so plan for two thirds of the memory
    # budget. The live memory guard still stops the run at the whole budget.
    bound=max(samples)
    if bound>=limit_bytes:
        raise ValueError(f'one replay worker needs more than the {limit_bytes/2**30:g} GiB memory budget')
    target=limit_bytes*2//3
    per_worker=math.ceil(bound*1.25)
    workers=max(1,min(max(1,requested),(target-1)//per_worker))
    return dict(workers=workers,target_bytes=target,
                one_worker_samples_bytes=samples,observed_pipeline_peak_bytes=observed_pipeline_peak,
                per_worker_projection_bytes=per_worker,projected_footprint_bytes=workers*per_worker,
                margin=1.25,scope='current sampled one-worker owned tree; historical pipeline peak is telemetry only')
