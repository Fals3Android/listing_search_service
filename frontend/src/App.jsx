import React, { useEffect, useState } from 'react';
import { useDebounce } from 'use-debounce';

// component to fetch listings with optional filters
function Listings({ filters }) {
  const [listings, setListings] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const params = new URLSearchParams();
    Object.entries(filters).forEach(([k, v]) => {
      if (v !== '' && v !== null && v !== undefined) {
        params.append(k, v);
      }
    });
    const url = params.toString() ? `/listings?${params.toString()}` : '/listings';
    setLoading(true);
    fetch(url)
      .then((r) => {
        if (!r.ok) throw new Error('Network response was not ok');
        return r.json();
      })
      .then(setListings)
      .catch(setError)
      .finally(() => setLoading(false));
  }, [filters]);

  if (loading) return <p>Loading listings…</p>;
  if (error) return <p>Error loading listings: {error.message}</p>;

  return (
    <ul>
      {listings.map((l) => (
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

function App() {
  /* Health status */
  const [status, setStatus] = useState('loading...');
  useEffect(() => {
    fetch('/health')
      .then((r) => r.json())
      .then((data) => setStatus(data.status))
      .catch(() => setStatus('error'));
  }, []);

  /* Filters state */
  const [filters, setFilters] = useState({
    minPrice: '',
    maxPrice: '',
    minBedrooms: '',
    city: '',
    q: '',
  });
  const [debouncedFilters] = useDebounce(filters, 300);

  /* Update listings when debounced filters change */
  const [listingsProps, setListingsProps] = useState(debouncedFilters);
  useEffect(() => {
    setListingsProps(debouncedFilters);
  }, [debouncedFilters]);

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFilters((prev) => ({ ...prev, [name]: value }));
  };

  return (
    <div style={{ fontFamily: 'sans-serif', padding: '1rem' }}>
      <h1>Health Status: {status}</h1>

      <h2>Filter Listings</h2>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))', gap: '1rem', marginBottom: '1rem' }}>
        <input
          type="number"
          name="minPrice"
          placeholder="Min Price"
          value={filters.minPrice}
          onChange={handleChange}
          style={{ padding: '0.5rem' }} />
        <input
          type="number"
          name="maxPrice"
          placeholder="Max Price"
          value={filters.maxPrice}
          onChange={handleChange}
          style={{ padding: '0.5rem' }} />
        <input
          type="number"
          name="minBedrooms"
          placeholder="Min Bedrooms"
          value={filters.minBedrooms}
          onChange={handleChange}
          style={{ padding: '0.5rem' }} />
        <input
          type="text"
          name="city"
          placeholder="City"
          value={filters.city}
          onChange={handleChange}
          style={{ padding: '0.5rem' }} />
        <input
          type="text"
          name="q"
          placeholder="Search description"
          value={filters.q}
          onChange={handleChange}
          style={{ padding: '0.5rem' }} />
      </div>
      <button
        onClick={() => setFilters({ minPrice: '', maxPrice: '', minBedrooms: '', city: '', q: '' })}
        style={{ marginBottom: '1rem', padding: '0.5rem 1rem', cursor: 'pointer' }}
      >
        Clear All
      </button>
    
      <h2>Listings</h2>
      <Listings filters={listingsProps} />
    </div>
  );
}

export default App;
