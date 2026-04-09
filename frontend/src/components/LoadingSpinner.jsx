export function LoadingSkeleton() {
  return (
    <ul className="product-grid" aria-busy="true" aria-label="Loading results">
      {Array.from({ length: 8 }).map((_, i) => (
        <li key={i} className="product-grid-item">
          <div className="skeleton-card">
            <div className="skeleton skeleton-image" />
            <div className="skeleton-body">
              <div className="skeleton skeleton-title" />
              <div className="skeleton skeleton-title short" />
              <div className="skeleton skeleton-price" />
            </div>
          </div>
        </li>
      ))}
    </ul>
  );
}
