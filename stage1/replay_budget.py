"""Conservative measured admission for stock replay tasks; no kernel cache."""
import math

TARGET_BYTES=24*2**30

def choose_workers(samples, observed_pipeline_peak, requested):
    if not samples or any(type(x) is not int or x<=0 for x in samples):
        raise ValueError('stock replay needs positive measured one-worker footprint samples')
    # Each pilot measures the current owned tree, including the driver. Count
    # that overhead once per worker as a conservative projection. A historical
    # build/index peak is telemetry, not a measurement of one replay worker:
    # retaining it here needlessly serialized replay after memory was released.
    # Unmeasured modules remain subject to the unchanged live memory guards.
    bound=max(samples)
    per_worker=math.ceil(bound*1.25)
    available=(TARGET_BYTES-1)//per_worker
    if available<1:
        raise ValueError('one-worker replay projection exceeds the 24 GiB admission target')
    workers=min(max(1,requested),5,available)
    return dict(workers=workers,target_bytes=TARGET_BYTES,
                one_worker_samples_bytes=samples,observed_pipeline_peak_bytes=observed_pipeline_peak,
                per_worker_projection_bytes=per_worker,projected_footprint_bytes=workers*per_worker,
                margin=1.25,scope='current sampled one-worker owned tree; historical pipeline peak is telemetry only')
