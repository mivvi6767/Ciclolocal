"""Canonical presentation over unchanged scoped offers and observations."""

from collections import defaultdict

from sqlalchemy import select

from app.catalogue.identity_models import ProductMembership, VariantMembership
from app.schemas import Listing, ProductGroup, ProductVariantGroup, RecommendedProduct


def product_key(listing: Listing) -> str:
    return listing.canonical_product_id or listing.product_id


def apply_memberships(db, scope, listings):
    if not listings:
        return listings
    products = dict(db.execute(select(ProductMembership.id, ProductMembership.canonical_id).where(
        ProductMembership.dataset_scope == scope,
        ProductMembership.id.in_({product_key(listing) for listing in listings}),
    )).all())
    variants = dict(db.execute(select(VariantMembership.id, VariantMembership.canonical_id).where(
        VariantMembership.dataset_scope == scope,
        VariantMembership.id.in_({listing.variant_id for listing in listings if listing.variant_id}),
    )).all())
    return [listing.model_copy(update={
        "canonical_product_id": products.get(product_key(listing), product_key(listing)),
        "canonical_variant_id": variants.get(listing.variant_id, listing.variant_id),
    }) for listing in listings]


def group_listings(listings: list[Listing]) -> list[ProductGroup]:
    products = defaultdict(list)
    for listing in listings:
        products[product_key(listing)].append(listing)

    groups = []
    for id_, offers in products.items():
        variants = defaultdict(list)
        for offer in offers:
            variants[offer.canonical_variant_id or offer.variant_id or offer.id].append(offer)
        groups.append(ProductGroup(id=id_, representative=offers[0], variants=[
            ProductVariantGroup(id=variant, label=group[0].variant_label,
                                pack_quantity=group[0].pack_quantity, offers=group)
            for variant, group in variants.items()
        ]))
    return groups


def group_recommendations(recommendations):
    priorities = {}
    options = defaultdict(list)
    for priority in ("matches", "verify_first", "over_budget", "community"):
        for option in getattr(recommendations, priority):
            id_ = product_key(option.listing)
            priorities.setdefault(id_, priority)
            options[id_].append(option)
    return [
        RecommendedProduct(product=group, priority=priorities[group.id], options=options[group.id])
        for group in group_listings([option.listing for group in options.values() for option in group])
    ]
