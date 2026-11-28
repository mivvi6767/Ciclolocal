"""Import public OpenStreetMap geography independently of catalogue evidence."""

import argparse
import gzip
import hashlib
import itertools
import json
import re
from collections import Counter
from contextlib import contextmanager
from datetime import datetime
from math import isfinite
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

import httpx
from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert as postgres_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.exc import SQLAlchemyError

from app.catalogue.models import Retailer, RetailerLocation, Source
from app.catalogue.normalize import as_utc, key
from app.config import Settings
from app.database import make_engine, session_factory
from app.models import utcnow
from app.services.discovery import REFERENCE
from app.services.plans import insert_once

COUNTRIES = {
    "BZ": "belize",
    "GT": "guatemala",
    "HN": "honduras",
    "SV": "el-salvador",
    "NI": "nicaragua",
    "CR": "costa-rica",
    "PA": "panama",
}
ATTRIBUTION = "© OpenStreetMap contributors"
COPYRIGHT = "https://www.openstreetmap.org/copyright"
LICENSE = "https://opendatacommons.org/licenses/odbl/1-0/"
GEOFABRIK = "https://download.geofabrik.de/central-america/"
KINDS = {
    "pharmacy": "Farmacia",
    "supermarket": "Supermercado",
    "convenience": "Tienda de conveniencia",
    "community": "Organización comunitaria",
}
OVERPASS_MAX = 100
FEATURE_TAGS = (
    ("amenity", "pharmacy"), ("amenity", "community_centre"),
    ("shop", "pharmacy"), ("shop", "supermarket"), ("shop", "convenience"),
    ("office", "ngo"), ("office", "charity"), ("social_facility", "food_bank"),
)


def classify(tags):
    if (
        tags.get("access") in {"no", "private"}
        or tags.get("private") == "yes"
        or tags.get("social_facility") in {"shelter", "group_home", "assisted_living", "nursing_home"}
        or {"abused", "victim", "victims"}.intersection((tags.get("social_facility:for") or "").split(";"))
    ):
        return None
    if tags.get("amenity") == "pharmacy" or tags.get("shop") == "pharmacy":
        return "pharmacy"
    if tags.get("shop") in {"supermarket", "convenience"}:
        return tags.get("shop")
    if (
        tags.get("amenity") == "community_centre"
        or tags.get("office") in {"ngo", "charity"}
        or tags.get("social_facility") == "food_bank"
    ):
        return "community"
    return None


def position(latitude, longitude):
    return isfinite(latitude) and isfinite(longitude) and -90 <= latitude <= 90 and -180 <= longitude <= 180


def public_feature(country, object_type, object_id, tags, latitude, longitude):
    kind = classify(tags)
    tagged_country = (tags.get("addr:country") or "").strip().upper()
    if (
        not kind or object_type not in {"node", "way", "relation"} or object_id <= 0
        or (len(tagged_country) == 2 and tagged_country != country)
        or not position(latitude, longitude)
    ):
        return None

    def tag(name, maximum=200):
        value = (tags.get(name) or "").strip()
        return value[:maximum] or None

    name = tag("name")
    brand = tag("brand")
    wikidata = tag("brand:wikidata") or ""
    organization = wikidata if re.fullmatch(r"Q[1-9][0-9]*", wikidata) else f"{object_type}/{object_id}"
    street = tag("addr:street")
    number = tag("addr:housenumber", 40)
    return {
        "id": key("osm-location", object_type, object_id),
        "retailer_id": key("osm-organization", country, organization),
        "branch_name": name,
        "organization_name": (brand if organization == wikidata else None) or name or KINDS[kind],
        "country_code": country,
        "osm_type": object_type,
        "osm_id": object_id,
        "osm_kind": kind,
        "osm_position": "node" if object_type == "node" else "mapped_center",
        "external_location_id": f"{object_type}/{object_id}",
        "location_source_url": f"https://www.openstreetmap.org/{object_type}/{object_id}",
        "latitude": latitude,
        "longitude": longitude,
        "administrative_area_1": tag("addr:state") or tag("addr:province"),
        "administrative_area_2": tag("addr:county"),
        "administrative_area_3": tag("addr:district"),
        "locality": tag("addr:city") or tag("addr:town") or tag("addr:village"),
        "neighborhood": tag("addr:suburb") or tag("addr:neighbourhood"),
        "street_address": " ".join(filter(None, (street, number))) if street else None,
        "postal_code": tag("addr:postcode", 32),
        "formatted_address": tag("addr:full", 500),
    }


def envelope_center(points):
    lons, lats = zip(*points)
    return (min(lats) + max(lats)) / 2, (min(lons) + max(lons)) / 2


def extract_features(path, country):
    import osmium
    import shapely

    with osmium.io.Reader(str(path)) as reader:
        timestamp = reader.header().get("osmosis_replication_timestamp")
    if not timestamp:
        raise ValueError("The regional extract must include an OSM replication timestamp")
    snapshot = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    if snapshot.tzinfo is None or snapshot > utcnow():
        raise ValueError("Invalid extract snapshot timestamp")
    features = {}
    with gzip.open(REFERENCE / "osm-country-clip.json.gz", "rt", encoding="utf-8") as file:
        border = shapely.make_valid(shapely.geometry.shape(json.load(file)[country]))
    shapely.prepare(border)

    processor = (
        osmium.FileProcessor(str(path))
        .with_locations("flex_mem")
        .with_areas(osmium.filter.TagFilter(*FEATURE_TAGS))
        .with_filter(osmium.filter.TagFilter(*FEATURE_TAGS))
    )
    for obj in processor:
        if isinstance(obj, osmium.osm.Node) and obj.location.valid():
            object_type, object_id = "node", obj.id
            latitude, longitude = obj.location.lat, obj.location.lon
        elif isinstance(obj, osmium.osm.Way):
            points = [(n.lon, n.lat) for n in obj.nodes if n.location.valid()]
            if not points or len(points) != len(obj.nodes):
                continue
            object_type, object_id = "way", obj.id
            latitude, longitude = envelope_center(points)
        elif isinstance(obj, osmium.osm.Area) and not obj.from_way():
            points = [(n.lon, n.lat) for ring in obj.outer_rings() for n in ring if n.location.valid()]
            if not points:
                continue
            object_type, object_id = "relation", obj.orig_id()
            latitude, longitude = envelope_center(points)
        else:
            continue
        feature = public_feature(country, object_type, object_id, obj.tags, latitude, longitude)
        if feature and shapely.intersects_xy(border, longitude, latitude):
            features[feature["id"]] = feature
    return snapshot, list(features.values())


@contextmanager
def geofabrik_download(client, url):
    for _ in range(4):
        with client.stream("GET", url) as response:
            if response.is_redirect:
                target = response.url.join(response.headers["Location"])
                if (target.scheme != "https" or target.host != "download.geofabrik.de"
                    or not target.path.startswith("/central-america/") or target.userinfo):
                    raise ValueError("Unexpected Geofabrik download redirect")
                url = target
                continue
            response.raise_for_status()
            yield response
            return
    raise ValueError("Too many Geofabrik download redirects")


def download_extract(client, country, folder):
    filename = COUNTRIES[country] + "-latest.osm.pbf"
    url = f"{GEOFABRIK}{COUNTRIES[country]}/{filename}"
    with geofabrik_download(client, url + ".md5") as response:
        response.read()
        expected = response.text.split()[0].lower() if response.text.strip() else ""
    if not re.fullmatch(r"[a-f0-9]{32}", expected):
        raise ValueError("Invalid provider checksum")
    # Geofabrik publishes MD5 to check integrity. HTTPS authenticates the download origin.
    checksum = hashlib.md5(usedforsecurity=False)
    path = folder / filename
    size = 0
    with geofabrik_download(client, url) as response, path.open("wb") as output:
        for chunk in response.iter_bytes(256 * 1024):
            size += len(chunk)
            if size > 600 * 1024 * 1024:
                raise ValueError("The country extract exceeds the configured 600 MiB download limit")
            checksum.update(chunk)
            output.write(chunk)
    if checksum.hexdigest() != expected:
        raise ValueError("Geofabrik extract checksum mismatch")
    return path


def bounded_overpass(client, url, country, latitude, longitude, radius_km):
    if not position(latitude, longitude) or not isfinite(radius_km) or not 0.1 <= radius_km <= 3:
        raise ValueError("Overpass requires valid coordinates and a radius of 0.1–3 kilometres")
    endpoint = urlsplit(url)
    if endpoint.scheme != "https" or not endpoint.hostname or endpoint.username or endpoint.password:
        raise ValueError("Overpass requires a configured HTTPS endpoint")
    nearby = f'(area.country)(around:{round(radius_km * 1000)},{latitude:.6f},{longitude:.6f})'
    filters = (
        '["amenity"~"^(pharmacy|community_centre)$"]',
        '["shop"~"^(pharmacy|supermarket|convenience)$"]',
        '["office"~"^(ngo|charity)$"]',
        '["social_facility"="food_bank"]',
    )
    matches = "".join(f"nwr{nearby}{tags};" for tags in filters)
    query = (
        f'[out:json][timeout:15][maxsize:8388608];'
        f'area["ISO3166-1"="{country}"]["admin_level"="2"]->.country;'
        f'({matches});out center {OVERPASS_MAX};'
    )
    with client.stream("GET", url, params={"data": query}, timeout=httpx.Timeout(25, connect=5)) as response:
        response.raise_for_status()
        body = bytearray()
        for chunk in response.iter_bytes():
            body.extend(chunk)
            if len(body) > 512 * 1024:
                raise ValueError("Overpass response exceeds 512 KiB")
    data = json.loads(body)
    if "remark" in data or "elements" not in data or "osm3s" not in data:
        raise ValueError("Overpass did not return a complete spot-check response")
    snapshot = datetime.fromisoformat(data["osm3s"]["timestamp_osm_base"].replace("Z", "+00:00"))
    features = {}
    for row in data["elements"][:OVERPASS_MAX]:
        center = row if row["type"] == "node" else row.get("center", {})
        if "lat" not in center or "lon" not in center:
            continue
        feature = public_feature(country, row["type"], row["id"], row.get("tags", {}), center["lat"], center["lon"])
        if feature:
            features[feature["id"]] = feature
    return snapshot, list(features.values())


def apply_snapshot(db, country, snapshot, features, *, complete):
    source_id = "osm-" + country.lower()
    now = utcnow()
    source = {
        "id": source_id,
        "dataset_scope": "live",
        "name": f"OpenStreetMap geography ({country})",
        "homepage": GEOFABRIK + COUNTRIES[country] + ".html",
        "acquisition_method": "openstreetmap",
        "permission_status": "approved",
        "terms_url": COPYRIGHT,
        "license_url": LICENSE,
        "reviewed_at": now,
        "reviewer": "CicloLocal",
        "allowed_uses": ["osm-geography"],
        "attribution": ATTRIBUTION,
        "refresh_policy": "Monthly regional extract, separate from product collection",
        "country_code": country,
        "enabled": False,
    }
    insert_once(db, Source.__table__, source, ["dataset_scope", "id"])
    registry = db.scalar(
        select(Source).where(Source.dataset_scope == "live", Source.id == source_id).with_for_update()
    )
    if registry.geography_snapshot_at and snapshot < as_utc(registry.geography_snapshot_at):
        return {"ignored_older_snapshot": True}

    insert = postgres_insert if db.get_bind().dialect.name == "postgresql" else sqlite_insert
    organizations = {}
    locations = []
    for feature in features:
        organization = feature["retailer_id"]
        organizations.setdefault(organization, {
            "id": organization, "dataset_scope": "live", "source_id": source_id,
            "display_name": feature["organization_name"], "channel": "physical",
        })
        locations.append({
            **{k: v for k, v in feature.items() if k != "organization_name"},
            "dataset_scope": "live",
            "osm_snapshot_at": snapshot,
            "osm_active": True,
            "location_verified_at": now,
            "created_at": now,
            "updated_at": now,
        })

    for batch in itertools.batched(organizations.values(), 150):
        statement = insert(Retailer.__table__).values(list(batch))
        db.execute(statement.on_conflict_do_update(
            index_elements=["dataset_scope", "id"],
            set_={"display_name": statement.excluded.display_name},
        ))
    location = RetailerLocation.__table__
    applied = 0
    for batch in itertools.batched(locations, 150):
        statement = insert(location).values(list(batch))
        applied += len(db.scalars(statement.on_conflict_do_update(
            index_elements=["dataset_scope", "id"],
            set_={k: statement.excluded[k] for k in batch[0] if k not in {"id", "dataset_scope", "created_at"}},
            where=(location.c.country_code == country) & (location.c.osm_snapshot_at <= snapshot),
        ).returning(location.c.id)).all())

    retired = 0
    if complete:
        retired = len(db.scalars(update(RetailerLocation).where(
            RetailerLocation.dataset_scope == "live",
            RetailerLocation.country_code == country,
            RetailerLocation.osm_type.is_not(None),
            RetailerLocation.osm_active.is_(True),
            RetailerLocation.osm_snapshot_at < snapshot,
        ).values(osm_active=False, updated_at=now).returning(RetailerLocation.id)).all())
        registry.geography_snapshot_at = snapshot
        registry.last_success_at = now
    return {"upserted": applied, "skipped": len(locations) - applied, "retired": retired}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--extract", type=Path)
    mode.add_argument("--download", action="store_true")
    mode.add_argument("--overpass", action="store_true")
    mode.add_argument("--scheduled", action="store_true")
    parser.add_argument("--country", choices=COUNTRIES)
    parser.add_argument("--lat", type=float)
    parser.add_argument("--lon", type=float)
    parser.add_argument("--radius-km", type=float, default=2)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--full-extract", action="store_true", help="Treat a locally checksum-verified country extract as complete")
    args = parser.parse_args()
    if (args.extract or args.overpass) and not args.country:
        parser.error("A local extract or a bounded query requires --country")
    if args.overpass and (args.lat is None or args.lon is None):
        parser.error("Overpass requires --lat and --lon")
    if args.scheduled and args.country:
        parser.error("The scheduled job refreshes all seven countries")
    if args.full_extract and not args.extract:
        parser.error("--full-extract requires --extract")
    settings = Settings()
    agent = settings.osm_user_agent.strip()
    if args.overpass and not agent:
        parser.error("Set OSM_USER_AGENT to identify the project to Overpass")
    apply = args.apply or args.scheduled
    if apply:
        engine = make_engine(settings.catalogue_import_url("live"))
        factory = session_factory(engine)
    complete = args.download or args.scheduled or args.full_extract
    failed = False
    with TemporaryDirectory(prefix="ciclolocal-osm-") as folder, httpx.Client(
        timeout=httpx.Timeout(60, connect=10), headers={"User-Agent": agent or "CicloLocal regional OSM importer"}
    ) as client:
        for country in [args.country] if args.country else COUNTRIES:
            try:
                if args.overpass:
                    snapshot, features = bounded_overpass(
                        client, settings.osm_overpass_url, country, args.lat, args.lon, args.radius_km,
                    )
                else:
                    path = args.extract or download_extract(client, country, Path(folder))
                    snapshot, features = extract_features(path, country)
                    if not args.extract:
                        path.unlink()
                    if not features:
                        raise ValueError("An empty country extract cannot update the catalogue")
                counts = Counter(feature["osm_kind"] for feature in features)
                report = {"country": country, "snapshot": snapshot.isoformat(), "found": dict(counts)}
                if apply:
                    with factory.begin() as db:
                        report.update(apply_snapshot(db, country, snapshot, features, complete=complete))
                print(json.dumps(report), flush=True)
            except httpx.HTTPError as error:
                failed = True
                detail = f"HTTP {error.response.status_code}" if isinstance(error, httpx.HTTPStatusError) else type(error).__name__
                print(json.dumps({"country": country, "error": detail}), flush=True)
            except SQLAlchemyError as error:
                failed = True
                print(json.dumps({"country": country, "error": type(error).__name__}), flush=True)
            except (OSError, ValueError, ImportError) as error:
                failed = True
                print(json.dumps({"country": country, "error": str(error)}), flush=True)
    if apply:
        engine.dispose()
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
