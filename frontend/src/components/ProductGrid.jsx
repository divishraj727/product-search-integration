import ProductCard from "./ProductCard.jsx";

export default function ProductGrid({ items }) {
  if (!items?.length) return null;

  return (
    <ul className="product-grid" aria-label="Search results">
      {items.map((item) => (
        <li key={item.id} className="product-grid-item">
          <ProductCard item={item} />
        </li>
      ))}
    </ul>
  );
}
