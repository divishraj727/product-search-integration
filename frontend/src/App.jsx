import SearchBar from "./components/SearchBar.jsx";
import Filters from "./components/Filters.jsx";
import ProductGrid from "./components/ProductGrid.jsx";
import Pagination from "./components/Pagination.jsx";
import { LoadingSkeleton } from "./components/LoadingSpinner.jsx";
import { useSearch } from "./hooks/useSearch.js";

export default function App() {
  const {
    query,
    results,
    loading,
    error,
    filters,
    pagination,
    handleQueryChange,
    handleSubmit,
    handleFilterChange,
    handlePageChange,
  } = useSearch();

  const hasResults = results?.items?.length > 0;
  const isEmpty = results && !loading && results.items.length === 0;
  const showFilters = hasResults || loading || isEmpty;

  return (
    <div className="app">
      <header className="app-header">
        <div className="header-inner">
          <div className="logo">
            <span className="logo-e">e</span>
            <span className="logo-b">B</span>
            <span className="logo-a">a</span>
            <span className="logo-y">y</span>
            <span className="logo-text"> Search</span>
          </div>
        </div>
      </header>

      <main className="app-main">
        <section className="search-section" aria-label="Product search">
          <SearchBar
            query={query}
            loading={loading}
            onQueryChange={handleQueryChange}
            onSubmit={handleSubmit}
          />

          {showFilters && (
            <Filters filters={filters} onChange={handleFilterChange} />
          )}
        </section>

        {error && (
          <div className="error-banner" role="alert">
            <span className="error-icon">⚠</span>
            <span>{error}</span>
          </div>
        )}

        {!error && results && (
          <div className="results-header">
            <p className="results-count">
              {results.total.toLocaleString()} result{results.total !== 1 ? "s" : ""} for{" "}
              <strong>"{query}"</strong>
            </p>
          </div>
        )}

        {loading && <LoadingSkeleton />}

        {!loading && isEmpty && (
          <div className="empty-state" role="status">
            <span className="empty-icon">🔍</span>
            <p>No results found for <strong>"{query}"</strong>.</p>
            <p className="empty-hint">Try different keywords or adjust your filters.</p>
          </div>
        )}

        {!loading && hasResults && (
          <>
            <ProductGrid items={results.items} />
            <Pagination
              page={pagination.page}
              limit={pagination.limit}
              total={results.total}
              onPageChange={handlePageChange}
            />
          </>
        )}

        {!query && !loading && !results && (
          <div className="landing-hint" aria-hidden="true">
            <p>Search millions of eBay listings in real time.</p>
          </div>
        )}
      </main>

      <footer className="app-footer">
        <p>Divish Raj O</p>
      </footer>
    </div>
  );
}
