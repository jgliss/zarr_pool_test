import xarray
import tempfile
import s3fs
import zarr

# note this if you use zarr v3: https://github.com/zarr-developers/zarr-python/issues/2706

url = 'gs://gcp-public-data-arco-era5/ar/full_37-1h-0p25deg-chunk-1.zarr-v3'
ds = xarray.open_zarr(
    url,
    chunks=None,
    storage_options=dict(token='anon'),
)
ar_full_37_1h = ds.sel(time=slice(ds.attrs['valid_time_start'], ds.attrs['valid_time_stop']))

vars_of_interest = [
    "2m_temperature",
    "total_precipitation"]
timeslice = slice('2023-01-01T00:00:00', '2023-01-02T00:00:00')
subset = ar_full_37_1h[vars_of_interest].sel(time=timeslice)

fs = s3fs.S3FileSystem(
    client_kwargs={
        'endpoint_url': "http://localhost:30000"  # MinIO API port
    },
    key="jonasgliss",
    secret="jonasgliss",
)

bucket_name = "zarr-test"
target_prefix = "era5-day1-2023-temp-precip.zarr"
target_path = f"{bucket_name}/{target_prefix}"

# Make sure bucket exists
if not fs.exists(bucket_name):
    print(f"🪣 Creating bucket '{bucket_name}'...")
    fs.mkdir(bucket_name)

print(f"💾 Saving subset to {target_path}...")
zarr_ver = int(zarr.__version__.split('.')[0])
if zarr_ver < 3:
    # Zarr v2
    store = fs.get_mapper(target_path)
else:
    store = zarr.storage.FsspecStore(fs, path=str(target_path))
subset.to_zarr(store, mode='w', consolidated=True)
print(f"✅ Saved subset to {target_path}")