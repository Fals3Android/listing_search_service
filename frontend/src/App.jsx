import React, { useEffect, useState } from 'react';
import { useDebounce } from 'use-debounce';

/**
 * Listings
 * Fetches listings using optional filter parameters and page number.
 */
function Listings({ filters, page }) {
  const [listings, setListings] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const params = new URLSearchParams();

    Object.entries(filters).forEach(([k, v]) => {
      if (v !== '' && v !== null && v !== undefined) params.append(k, v);
    });

    if (page && page > 0) params.append('page', page);

    const url = params.toString() ? `/listings?${params.toString()}` : '/listings';

    setLoading(true);
    fetch(url)
      .then(r => {
        if (!r.ok) throw new Error('Network response was not ok');
        return r.json();
      })
      .then(setListings)
      .catch(setError)
      .finally(() => setLoading(false));
  }, [filters, page]);

  if (loading) return <p>Loading listings…</p>;
  if (error) return <p>Error loading listings: {error.message}</p>;

  return (
    <ul>
      {listings.map(l => (
        <li key={l.id} style={{ marginBottom: '1rem' }}>
          <strong>{l.address}</strong> — <em>{l.city}, {l.state}</em>
          <br />
          Price: ${l.price.toLocaleString()} | {l.bedrooms}br / {l.bathrooms}ba | {l.sqft} sqft
          <br />
          <small>{l.description}</small>
        </li>
      ))}
    </ul>
  );
}

/**
 * App
 * Handles health status, filters, pagination, and renders listings.
 */
function App() {
  /* Health status */
  const [status, setStatus] = useState('loading...');
  useEffect(() => {
    fetch('/health')
      .then(r => r.json())
      .then(data => setStatus(data.status))
      .catch(() => setStatus('error'));
  }, []);

  /* Filter state */
  const [filters, setFilters] = useState({
    minPrice: '',
    maxPrice: '',
    minBedrooms: '',
    city: '',
    q: '',
  });
  const [debouncedFilters] = useDebounce(filters, 300);

  /* Pagination state */
  const [page, setPage] = useState(1);

  /* Reset page to 1 when filters change */
  useEffect(() => setPage(1), [debouncedFilters]);

  /* Handle filter changes */
  const handleChange = e => {
    const { name, value } = e.target;
    setFilters(prev => ({ ...prev, [name]: value }));
  };

  /* Pagination controls */
  const handlePrev = () => setPage(p => Math.max(1, p - 1));
  const handleNext = () => setPage(p => p + 1); // no total‑count check

  return (
    <div style={{ fontFamily: 'sans-serif', padding: '1rem' }}>
      {/* <h1>Health Status: {status}</h1> */}

      <h2>Filter Listings</h2>
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))',
          gap: '1rem',
          marginBottom: '1rem',
        }}
      >
        <input
          type="number"
          name="minPrice"
          placeholder="Min Price"
          value={filters.minPrice}
          onChange={handleChange}
          style={{ padding: '0.5rem' }}
        />
        <input
          type="number"
          name="maxPrice"
          placeholder="Max Price"
          value={filters.maxPrice}
          onChange={handleChange}
          style={{ padding: '0.5rem' }}
        />
        <input
          type="number"
          name="minBedrooms"
          placeholder="Min Bedrooms"
          value={filters.minBedrooms}
          onChange={handleChange}
          style={{ padding: '0.5rem' }}
        />
        <input
          type="text"
          name="city"
          placeholder="City"
          value={filters.city}
          onChange={handleChange}
          style={{ padding: '0.5rem' }}
        />
        <input
          type="text"
          name="q"
          placeholder="Search description"
          value={filters.q}
          onChange={handleChange}
          style={{ padding: '0.5rem' }}
        />
        <button
          onClick={() =>
            setFilters({
              minPrice: '',
              maxPrice: '',
              minBedrooms: '',
              city: '',
              q: '',
            })
          }
          style={{ marginTop: '0.5rem', padding: '0.5rem 1rem', cursor: 'pointer' }}
        >
          Clear All
        </button>
      </div>

      <h2>Listings (Page {page})</h2>
      <Listings filters={debouncedFilters} page={page} />

      <div style={{ marginTop: '1rem' }}>
        <button
          onClick={handlePrev}
          disabled={page === 1}
          style={{ marginRight: '0.5rem' }}
        >
          Previous
        </button>
        <button onClick={handleNext}>Next</button>
      </div>
    </div>
  );
}

export default App;
