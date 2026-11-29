import { useState } from "react";
import axios from "axios";

function App() {
  const [ticker, setTicker] = useState("");
  const [stock, setStock] = useState(null);

  const fetchStock = async () => {
    try {
      const response = await axios.get(
        `http://127.0.0.1:8000/stocks/${ticker}`
      );

      setStock(response.data);
    } catch (error) {
      alert("Error calling backend");
    }
  };

  return (
    <div style={{ padding: "20px" }}>
      <h1>📈 Stock Research Assistant</h1>

      <input
        type="text"
        placeholder="Enter stock ticker"
        value={ticker}
        onChange={(e) => setTicker(e.target.value)}
      />

      <button onClick={fetchStock}>
        Search
      </button>

      {stock && (
        <div style={{ marginTop: "20px" }}>
          <h2>{stock.company_name}</h2>

          <p>Ticker: {stock.ticker}</p>

          <p>Sector: {stock.sector}</p>

          <p>Current Price: {stock.current_price}</p>

          <p>Market Cap: {stock.market_cap}</p>
        </div>
      )}
    </div>
  );
}

export default App;