import { useState, useCallback, useRef } from "react";

const API_BASE = import.meta.env.VITE_API_URL || "";
const DEBOUNCE_MS = 500;
const DEFAULT_LIMIT = 20;

export function useSearch() {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [filters, setFilters] = useState({
    condition: "",
    min_price: "",
    max_price: "",
  });
  const [pagination, setPagination] = useState({
    page: 1,
    limit: DEFAULT_LIMIT,
    total: 0,
  });

  const debounceTimer = useRef(null);

  const fetchResults = useCallback(
    async (searchQuery, activeFilters, page = 1) => {
      if (!searchQuery.trim()) return;

      setLoading(true);
      setError(null);

      const offset = (page - 1) * DEFAULT_LIMIT;
      const params = new URLSearchParams({ q: searchQuery, limit: DEFAULT_LIMIT, offset });

      if (activeFilters.condition) params.set("condition", activeFilters.condition);
      if (activeFilters.min_price) params.set("min_price", activeFilters.min_price);
      if (activeFilters.max_price) params.set("max_price", activeFilters.max_price);

      try {
        const res = await fetch(`${API_BASE}/api/search?${params}`);
        const data = await res.json();

        if (!res.ok) {
          throw new Error(data.error || `Server error ${res.status}`);
        }

        setResults(data);
        setPagination((prev) => ({ ...prev, total: data.total, page }));
      } catch (err) {
        setError(err.message);
        setResults(null);
      } finally {
        setLoading(false);
      }
    },
    []
  );

  const handleQueryChange = useCallback(
    (value) => {
      setQuery(value);
      clearTimeout(debounceTimer.current);
      debounceTimer.current = setTimeout(() => {
        fetchResults(value, filters, 1);
      }, DEBOUNCE_MS);
    },
    [fetchResults, filters]
  );

  const handleSubmit = useCallback(
    (e) => {
      e?.preventDefault();
      clearTimeout(debounceTimer.current);
      fetchResults(query, filters, 1);
    },
    [fetchResults, query, filters]
  );

  const handleFilterChange = useCallback(
    (newFilters) => {
      setFilters(newFilters);
      if (query.trim()) {
        fetchResults(query, newFilters, 1);
      }
    },
    [fetchResults, query]
  );

  const handlePageChange = useCallback(
    (page) => {
      fetchResults(query, filters, page);
      window.scrollTo({ top: 0, behavior: "smooth" });
    },
    [fetchResults, query, filters]
  );

  return {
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
  };
}
