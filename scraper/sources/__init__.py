from . import ashby, github_list, greenhouse, lever

FETCHERS = {
    "greenhouse": greenhouse.fetch,
    "lever": lever.fetch,
    "ashby": ashby.fetch,
    "github_list": github_list.fetch,
}


def fetch_jobs(source):
    try:
        fetcher = FETCHERS[source.source]
    except KeyError:
        raise ValueError(f"don't know how to read source '{source.source}' for {source.name}")
    return fetcher(source)
