import React, { useEffect, useState } from 'react';

function Listings() {
  const [listings, setListings] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    fetch('/listings')
      .then((r) => {
        if (!r.ok) throw new Error('Network response was not ok');
        return r.json();
      })
      .then(setListings)
      .catch(setError)
      .finally(() => setLoading(false));
  }, []);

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
  return (
    <div style={{ fontFamily: 'sans-serif', padding: '1rem' }}>
      <hr />
      <h2>Listings</h2>
      <Listings />
    </div>
  );
}

export default App;
