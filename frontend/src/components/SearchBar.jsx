export default function SearchBar({ query, loading, onQueryChange, onSubmit }) {
  return (
    <form className="search-form" onSubmit={onSubmit} role="search">
      <div className="search-input-wrapper">
        <svg className="search-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
          <circle cx="11" cy="11" r="8" />
          <path d="m21 21-4.35-4.35" />
        </svg>
        <input
          type="search"
          className="search-input"
          value={query}
          onChange={(e) => onQueryChange(e.target.value)}
          placeholder="Search for anything on eBay…"
          autoFocus
          aria-label="Search eBay products"
        />
        {loading && <span className="search-spinner" aria-hidden="true" />}
      </div>
      <button type="submit" className="search-btn" disabled={loading || !query.trim()}>
        Search
      </button>
    </form>
  );
}
