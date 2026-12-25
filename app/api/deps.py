"""Exercise 3: dependency injection.

get_search_service(request) returns request.app.state.search_service.

SearchServiceDep = Annotated[SearchService, Depends(get_search_service)] is the
alias endpoints use as a parameter type. Add it once SearchService exists
(build order step 6).
"""

import ipaddress
from typing import Annotated

from fastapi import Depends, Request

from app.services.search_service import SearchService


def get_search_service(request: Request) -> SearchService:
    return request.app.state.search_service


def get_visitor(request: Request) -> str:
    """The visitor's IP address, used to count their searches.

    Cloud Run appends the caller's address to X-Forwarded-For. A caller can send their own
    X-Forwarded-For, but only the entries before the last one, so only the last can be trusted.
    A load balancer in front of Cloud Run would add its own entry last and break this.
    """
    forwarded = ",".join(request.headers.getlist("x-forwarded-for"))
    last_entry = forwarded.rsplit(",", 1)[-1].strip()
    try:
        address = ipaddress.ip_address(last_entry)
    except ValueError:
        # No proxy in front, as in local development
        return request.client.host if request.client else "unknown"
    if address.version == 6:
        # One home connection usually owns a whole /64, so its addresses count as one visitor
        return str(ipaddress.ip_network((address, 64), strict=False))
    return str(address)


SearchServiceDep = Annotated[SearchService, Depends(get_search_service)]
VisitorDep = Annotated[str, Depends(get_visitor)]
