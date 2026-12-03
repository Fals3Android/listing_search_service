import React, { useEffect, useState } from 'react';
import { useDebounce } from 'use-debounce';

// Listings component: fetches listings based on an optional search query.
function Listings({ query }) {
  const [listings, setListings] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const url = query
      ? `/listings?q=${encodeURIComponent(query)}`
      : '/listings';

    setLoading(true);
    fetch(url)
      .then((r) => {
        if (!r.ok) throw new Error('Network response was not ok');
        return r.json();
      })
      .then(setListings)
      .catch(setError)
      .finally(() => setLoading(false));
  }, [query]);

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

  /* Search */
  const [searchText, setSearchText] = useState('');
  const [debouncedText] = useDebounce(searchText, 300); // 300ms debounce

  return (
    <div style={{ fontFamily: 'sans-serif', padding: '1rem' }}>
      <h1>Health Status: {status}</h1>

      <div style={{ marginTop: '1rem', marginBottom: '1rem' }}>
        <input
          type="text"
          placeholder="Search description…"
          value={searchText}
          onChange={(e) => setSearchText(e.target.value)}
          style={{ width: '100%', padding: '0.5rem', fontSize: '1rem' }}
        />
      </div>

      <h2>Listings</h2>
      <Listings query={debouncedText} />
    </div>
  );
}

export default App;
