const PLACEHOLDER_IMG = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='200' height='200' viewBox='0 0 200 200'%3E%3Crect width='200' height='200' fill='%23f0f0f0'/%3E%3Ctext x='50%25' y='50%25' text-anchor='middle' dy='.3em' font-size='40' fill='%23bbb'%3E%F0%9F%93%A6%3C/text%3E%3C/svg%3E";

function formatPrice(price, currency) {
  if (!price || price === "N/A") return "Price unavailable";
  const num = parseFloat(price);
  if (isNaN(num)) return price;
  return new Intl.NumberFormat("en-US", { style: "currency", currency: currency || "USD" }).format(num);
}

function formatShipping(cost, currency) {
  if (cost === null || cost === undefined) return null;
  const num = parseFloat(cost);
  if (isNaN(num)) return null;
  if (num === 0) return "Free shipping";
  return `+${new Intl.NumberFormat("en-US", { style: "currency", currency: currency || "USD" }).format(num)} shipping`;
}

export default function ProductCard({ item }) {
  const shipping = formatShipping(item.shipping_cost, item.shipping_currency);

  return (
    <a
      href={item.listing_url}
      target="_blank"
      rel="noopener noreferrer"
      className="product-card"
      aria-label={`${item.title} — ${formatPrice(item.price, item.currency)}`}
    >
      <div className="card-image-wrapper">
        <img
          src={item.image_url || PLACEHOLDER_IMG}
          alt={item.title}
          className="card-image"
          loading="lazy"
          onError={(e) => {
            e.currentTarget.src = PLACEHOLDER_IMG;
          }}
        />
        {item.condition && (
          <span className={`condition-badge condition-${item.condition_id}`}>
            {item.condition}
          </span>
        )}
      </div>

      <div className="card-body">
        <h3 className="card-title">{item.title}</h3>

        <div className="card-pricing">
          <span className="card-price">{formatPrice(item.price, item.currency)}</span>
          {shipping && (
            <span className={`card-shipping ${item.shipping_cost === "0.00" || item.shipping_cost === 0 ? "free-shipping" : ""}`}>
              {shipping}
            </span>
          )}
        </div>

        {item.seller && (
          <p className="card-seller">by {item.seller}</p>
        )}

        <span className="card-cta">View on eBay →</span>
      </div>
    </a>
  );
}
