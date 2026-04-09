const CONDITIONS = [
  { value: "", label: "Any condition" },
  { value: "NEW", label: "New" },
  { value: "LIKE_NEW", label: "Like New" },
  { value: "VERY_GOOD", label: "Very Good" },
  { value: "GOOD", label: "Good" },
  { value: "ACCEPTABLE", label: "Acceptable" },
  { value: "FOR_PARTS", label: "For Parts" },
];

export default function Filters({ filters, onChange }) {
  function update(field, value) {
    onChange({ ...filters, [field]: value });
  }

  return (
    <div className="filters" role="group" aria-label="Search filters">
      <select
        className="filter-select"
        value={filters.condition}
        onChange={(e) => update("condition", e.target.value)}
        aria-label="Filter by condition"
      >
        {CONDITIONS.map((c) => (
          <option key={c.value} value={c.value}>
            {c.label}
          </option>
        ))}
      </select>

      <div className="price-range">
        <span className="filter-label">Price</span>
        <input
          type="number"
          className="filter-input"
          placeholder="Min $"
          min="0"
          value={filters.min_price}
          onChange={(e) => update("min_price", e.target.value)}
          aria-label="Minimum price"
        />
        <span className="price-sep">–</span>
        <input
          type="number"
          className="filter-input"
          placeholder="Max $"
          min="0"
          value={filters.max_price}
          onChange={(e) => update("max_price", e.target.value)}
          aria-label="Maximum price"
        />
      </div>
    </div>
  );
}
