from . import greenhouse

FETCHERS = {
    "greenhouse": greenhouse.fetch,
}


def fetch_jobs(company):
    try:
        fetcher = FETCHERS[company.source]
    except KeyError:
        raise ValueError(f"don't know how to read source '{company.source}' for {company.name}")
    return fetcher(company)
