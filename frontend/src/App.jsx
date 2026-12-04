import React, { useEffect, useState } from 'react';
import { useDebounce } from 'use-debounce';

/* ---------------------  Listings  --------------------- */
function Listings({ listings }) {
  if (!listings || listings.length === 0) return <p>No results found.</p>;

  return (
    <ul style={{ listStyle: 'none', padding: 0, margin: 0 }}>
      {listings.map((l) => (
        <li key={l.id} style={{ marginBottom: '1rem' }}>
          <strong>{l.address}</strong> — <em>{l.city}, {l.state} {l.zip}</em>
          <br />
          Price: ${l.price.toLocaleString()} | {l.bedrooms}br / {l.bathrooms}ba | {l.sqft} sqft
          <br />
          <small>{l.description}</small>
          <br />
          <small>{l.status}</small>
        </li>
      ))}
    </ul>
  );
}

/**
 * FiltersBar
 * UI for filter inputs and clear button.
 */
function FiltersBar({ filters, onChange, onClear }) {
  const handleChange = e => {
    const { name, value } = e.target;
    onChange(prev => ({ ...prev, [name]: value }));
  };

  return (
    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(1, 1fr)', gap: '0.75rem' }}>
      <input
        type="text"
        name="address"
        placeholder="Search address"
        value={filters.address}
        onChange={handleChange}
        style={{ padding: '0.5rem' }}
      />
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
        name="minSqft"
        placeholder="Min Sqft"
        value={filters.minSqft}
        onChange={handleChange}
        style={{ padding: '0.5rem' }}
      />
      <input
        type="number"
        name="maxSqft"
        placeholder="Max Sqft"
        value={filters.maxSqft}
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
        type="number"
        name="minBathrooms"
        placeholder="Min Bathrooms"
        value={filters.minBathrooms}
        onChange={handleChange}
        style={{ padding: '0.5rem' }}
      />
      <input
        type="text"
        name="state"
        placeholder="State"
        value={filters.state}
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
        name="zip"
        placeholder="Zip"
        value={filters.zip}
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
      <input
        type="text"
        name="status"
        placeholder="Search status"
        value={filters.status}
        onChange={handleChange}
        style={{ padding: '0.5rem' }}
      />
      <button
        onClick={() => onClear()}
        style={{ padding: '0.5rem 1rem', cursor: 'pointer' }}
      >
        Clear All
      </button>
    </div>
  );
}

/* ---------------------  App  --------------------- */
function App() {
  /* Filter state */
  const [filters, setFilters] = useState({
    address: '',
    minPrice: '',
    maxPrice: '',
    minSqft: '',
    maxSqft: '',
    minBedrooms: '',
    minBathroooms: '',
    city: '',
    state: '',
    zip: '',
    q: '',
    status: '',
  });
  const [debouncedFilters] = useDebounce(filters, 300);

  /* Pagination state */
  const [totalListings, setTotalListings] = useState(0);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [listingsData, setListingsData] = useState([]);

  /* Reset page to 1 when filters change */
  useEffect(() => setPage(1), [debouncedFilters]);

  /* Fetch listings whenever filters or page change */
  useEffect(() => {
    const params = new URLSearchParams();
    Object.entries(debouncedFilters).forEach(([k, v]) => {
      if (v !== '' && v !== null && v !== undefined) params.append(k, v);
    });
    if (page && page > 0) params.append('page', page);
    const url = params.toString() ? `/listings?${params.toString()}` : '/listings';

    fetch(url)
      .then((r) => {
        if (!r.ok) throw new Error('Network response was not ok');
        return r.json();
      })
      .then((data) => {
        setListingsData(data.listings);
        setTotalPages(Math.ceil(data.total / 25) || 1);
        setTotalListings(data.total);
      })
      .catch((err) => console.error(err));
  }, [debouncedFilters, page]);

  const handlePrev = () => setPage((p) => Math.max(1, p - 1));
  const handleNext = () => setPage((p) => p + 1);

  return (
    <div style={{ fontFamily: 'sans-serif', padding: '1rem' }}>
      <div style={{ display: 'flex', gap: '1rem', marginTop: '1rem' }}>
        {/* Listings column */}
        <div style={{ flex: 2, overflowY: 'auto', position: 'relative' }}>
          <Listings listings={listingsData} />
          {/* Sticky pagination controls */}
          <div
            style={{
              position: 'fixed',
              width: '100%',
              bottom: '0',
              background: 'none',
              padding: '0.5rem 0',
              display: 'flex',
              justifyContent: 'center',
              gap: '0.5rem',
            }}
          >
            <button
              onClick={handlePrev}
              disabled={page === 1}
              style={{ padding: '0.5rem 1rem', cursor: 'pointer' }}
            >
              Previous
            </button>
            <button
              onClick={handleNext}
              disabled={page >= totalPages}
              style={{ padding: '0.5rem 1rem', cursor: 'pointer' }}
            >
              Next
            </button>
            <p>Page: {page} -  Total Pages: {totalPages} -  Total Listings: {totalListings}</p>
          </div>
        </div>

        {/* Filters column */}
        <div style={{ flex: 1, minWidth: '250px'}}>
          <FiltersBar
            filters={filters}
            onChange={setFilters}
            onClear={() => setFilters(
              { 
                minPrice: '', 
                maxPrice: '',
                minSqft: '', 
                maxSqft: '', 
                minBedrooms: '', 
                minBathrooms: '', 
                city: '', 
                state: '', 
                zip: '', 
                q: '' 
              }
            )}
          />
        </div>
      </div>
    </div>
  );
}


export default App;
