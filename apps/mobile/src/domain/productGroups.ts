import type { API } from "@ciclolocal/api-client";

export function productId(offer: API["Listing"]) {
  return offer.canonical_product_id ?? offer.product_id;
}

export function groupOffers(offers: API["Listing"][]): API["ProductGroup"][] {
  const products = new Map<string, API["ProductGroup"]>();
  for (const offer of offers) {
    const id = productId(offer);
    let product = products.get(id);
    if (!product) {
      product = { id, representative: offer, variants: [] };
      products.set(id, product);
    }
    const variantId = offer.canonical_variant_id ?? offer.variant_id ?? offer.id;
    let variant = product.variants.find((item) => item.id === variantId);
    if (!variant) {
      variant = { id: variantId, label: offer.variant_label, pack_quantity: offer.pack_quantity, offers: [] };
      product.variants.push(variant);
    }
    variant.offers.push(offer);
  }
  return [...products.values()];
}

export function recommendedProducts(result: API["Recommendations"]): API["RecommendedProduct"][] {
  if (result.products?.length) return result.products;
  const priorities = ["matches", "verify_first", "over_budget", "community"] as const;
  const all = priorities.flatMap((priority) => result[priority].map((option) => ({ priority, option })));
  return groupOffers(all.map(({ option }) => option.listing)).map((product) => {
    const entries = all.filter(({ option }) => productId(option.listing) === product.id);
    return { product, priority: entries[0].priority, options: entries.map(({ option }) => option) };
  });
}
