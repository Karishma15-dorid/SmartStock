import { useEffect, useState } from 'react';
import './App.css';

const API = 'http://127.0.0.1:8000';

function App() {
  const [page, setPage] = useState('Dashboard');
  const [summary, setSummary] = useState({});
  const [products, setProducts] = useState([]);
  const [warehouses, setWarehouses] = useState([]);
  const [vendors, setVendors] = useState([]);
  const [customers, setCustomers] = useState([]);
  const [inventory, setInventory] = useState([]);
  const [transactions, setTransactions] = useState([]);
  const [lowStock, setLowStock] = useState([]);
  const [error, setError] = useState('');

  const [form, setForm] = useState({});
  const [showForm, setShowForm] = useState(false);

  const empty = {
    product_name: '', sku: '', category: '', description: '',
    unit_price: '', reorder_level: 10, barcode: ''
  };

  const [productForm, setProductForm] = useState(empty);

  const [purchase, setPurchase] = useState({
    vendor_id: '', warehouse_id: '',
    items: [{ product_id: '', quantity: 1, unit_cost: '' }]
  });

  const [sale, setSale] = useState({
    customer_id: '', warehouse_id: '',
    items: [{ product_id: '', quantity: 1, unit_price: '' }]
  });

  const [transfer, setTransfer] = useState({
    from_warehouse: '', to_warehouse: '',
    items: [{ product_id: '', quantity: 1 }]
  });

  const [damage, setDamage] = useState({
    product_id: '', warehouse_id: '', quantity: '', reason: ''
  });

  const [adjustment, setAdjustment] = useState({
    product_id: '', warehouse_id: '', quantity_change: '', reason: ''
  });

  const [vendor, setVendor] = useState({
    vendor_name: '', contact_person: '', phone: '', email: '', address: ''
  });

  const [customer, setCustomer] = useState({
    customer_name: '', phone: '', email: '', address: ''
  });

  // Load data
  const loadData = async () => {
    try {
      const endpoints = [
        'reports/summary', 'products', 'warehouses', 'vendors',
        'customers', 'inventory', 'transactions', 'low-stock'
      ];

      const responses = await Promise.all(
        endpoints.map(endpoint => fetch(`${API}/${endpoint}`))
      );

      const data = await Promise.all(
        responses.map(async response => {
          if (!response.ok) return [];
          return response.json();
        })
      );

      setSummary(data[0] || {});
      setProducts(Array.isArray(data[1]) ? data[1] : []);
      setWarehouses(Array.isArray(data[2]) ? data[2] : []);
      setVendors(Array.isArray(data[3]) ? data[3] : []);
      setCustomers(Array.isArray(data[4]) ? data[4] : []);
      setInventory(Array.isArray(data[5]) ? data[5] : []);
      setTransactions(Array.isArray(data[6]) ? data[6] : []);
      setLowStock(Array.isArray(data[7]) ? data[7] : []);
      setError('');
    } catch {
      setError('Cannot connect to backend. Check whether FastAPI is running.');
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  // Common POST function
  const postData = async (endpoint, payload) => {
    const response = await fetch(`${API}/${endpoint}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });

    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.detail || data.message || 'Request failed');
    }

    await loadData();
    setShowForm(false);
    alert(data.message || 'Saved successfully!');
  };

  // Add product
  const addProduct = async e => {
    e.preventDefault();
    try {
      await postData('products', {
        ...productForm,
        unit_price: Number(productForm.unit_price),
        reorder_level: Number(productForm.reorder_level),
        barcode: productForm.barcode || null
      });
      setProductForm(empty);
    } catch (err) {
      alert(err.message);
    }
  };

  // Add warehouse
  const addWarehouse = async e => {
    e.preventDefault();
    try {
      await postData('warehouses', form);
      setForm({});
    } catch (err) {
      alert(err.message);
    }
  };

  // Add vendor
  const addVendor = async e => {
    e.preventDefault();
    try {
      await postData('vendors', vendor);
      setVendor({
        vendor_name: '', contact_person: '', phone: '', email: '', address: ''
      });
    } catch (err) {
      alert(err.message);
    }
  };

  // Add customer
  const addCustomer = async e => {
    e.preventDefault();
    try {
      await postData('customers', customer);
      setCustomer({
        customer_name: '', phone: '', email: '', address: ''
      });
    } catch (err) {
      alert(err.message);
    }
  };

  // Purchase
  const addPurchase = async e => {
    e.preventDefault();
    try {
      await postData('purchases', {
        vendor_id: purchase.vendor_id ? Number(purchase.vendor_id) : null,
        warehouse_id: Number(purchase.warehouse_id),
        items: purchase.items.map(i => ({
          product_id: Number(i.product_id),
          quantity: Number(i.quantity),
          unit_cost: Number(i.unit_cost)
        }))
      });
      setPurchase({
        vendor_id: '', warehouse_id: '',
        items: [{ product_id: '', quantity: 1, unit_cost: '' }]
      });
    } catch (err) {
      alert(err.message);
    }
  };

  // Sales
  const addSale = async e => {
    e.preventDefault();
    try {
      await postData('sales', {
        customer_id: sale.customer_id ? Number(sale.customer_id) : null,
        warehouse_id: Number(sale.warehouse_id),
        items: sale.items.map(i => ({
          product_id: Number(i.product_id),
          quantity: Number(i.quantity),
          unit_price: Number(i.unit_price)
        }))
      });
      setSale({
        customer_id: '', warehouse_id: '',
        items: [{ product_id: '', quantity: 1, unit_price: '' }]
      });
    } catch (err) {
      alert(err.message);
    }
  };

  // Stock transfer
  const addTransfer = async e => {
    e.preventDefault();
    try {
      await postData('transfers', {
        from_warehouse: Number(transfer.from_warehouse),
        to_warehouse: Number(transfer.to_warehouse),
        items: transfer.items.map(i => ({
          product_id: Number(i.product_id),
          quantity: Number(i.quantity)
        }))
      });
      setTransfer({
        from_warehouse: '', to_warehouse: '',
        items: [{ product_id: '', quantity: 1 }]
      });
    } catch (err) {
      alert(err.message);
    }
  };

  // Damaged stock
  const addDamage = async e => {
    e.preventDefault();
    try {
      await postData('damaged-stock', {
        product_id: Number(damage.product_id),
        warehouse_id: Number(damage.warehouse_id),
        quantity: Number(damage.quantity),
        reason: damage.reason
      });
      setDamage({
        product_id: '', warehouse_id: '', quantity: '', reason: ''
      });
    } catch (err) {
      alert(err.message);
    }
  };

  // Stock adjustment
  const addAdjustment = async e => {
    e.preventDefault();
    try {
      await postData('stock-adjustments', {
        product_id: Number(adjustment.product_id),
        warehouse_id: Number(adjustment.warehouse_id),
        quantity_change: Number(adjustment.quantity_change),
        reason: adjustment.reason
      });
      setAdjustment({
        product_id: '', warehouse_id: '', quantity_change: '', reason: ''
      });
    } catch (err) {
      alert(err.message);
    }
  };

  // Helpers
  const input = (value, setter, field, placeholder, type = 'text') => (
    <input
      type={type}
      placeholder={placeholder}
      value={value[field] ?? ''}
      onChange={e => setter({ ...value, [field]: e.target.value })}
      required
    />
  );

  const warehouseSelect = (value, setter, field, label = 'Select Warehouse') => (
    <select
      value={value[field] || ''}
      onChange={e => setter({ ...value, [field]: e.target.value })}
      required
    >
      <option value="">{label}</option>
      {warehouses.map(w => (
        <option key={w.warehouse_id} value={w.warehouse_id}>
          {w.warehouse_name}
        </option>
      ))}
    </select>
  );

  const productSelect = (value, setter, field) => (
    <select
      value={value[field] || ''}
      onChange={e => setter({ ...value, [field]: e.target.value })}
      required
    >
      <option value="">Select Product</option>
      {products.map(p => (
        <option key={p.product_id} value={p.product_id}>
          {p.product_name} ({p.sku})
        </option>
      ))}
    </select>
  );

  const table = (headers, rows) => (
    <div style={{ overflowX: 'auto' }}>
      <table>
        <thead>
          <tr>{headers.map(h => <th key={h}>{h}</th>)}</tr>
        </thead>
        <tbody>
          {rows.length ? rows.map((row, i) => (
            <tr key={i}>
              {row.map((cell, j) => <td key={j}>{cell ?? '-'}</td>)}
            </tr>
          )) : (
            <tr><td colSpan={headers.length}>No records found</td></tr>
          )}
        </tbody>
      </table>
    </div>
  );

  const itemRows = (data, setData, costField) => (
    <>
      {data.items.map((item, index) => (
        <div key={index} style={{
          display: 'flex', gap: '8px', flexWrap: 'wrap', margin: '12px 0'
        }}>
          <select
            value={item.product_id}
            onChange={e => {
              const items = [...data.items];
              items[index].product_id = e.target.value;
              setData({ ...data, items });
            }}
            required
          >
            <option value="">Select Product</option>
            {products.map(p => (
              <option key={p.product_id} value={p.product_id}>
                {p.product_name}
              </option>
            ))}
          </select>

          <input
            type="number"
            min="1"
            placeholder="Quantity"
            value={item.quantity}
            onChange={e => {
              const items = [...data.items];
              items[index].quantity = e.target.value;
              setData({ ...data, items });
            }}
            required
          />

          {costField && (
            <input
              type="number"
              min="0"
              step="0.01"
              placeholder={costField === 'unit_cost' ? 'Unit Cost' : 'Unit Price'}
              value={item[costField]}
              onChange={e => {
                const items = [...data.items];
                items[index][costField] = e.target.value;
                setData({ ...data, items });
              }}
              required
            />
          )}

          {data.items.length > 1 && (
            <button type="button" onClick={() => setData({
              ...data,
              items: data.items.filter((_, i) => i !== index)
            })}>
              Remove
            </button>
          )}
        </div>
      ))}

      <button type="button" onClick={() => setData({
        ...data,
        items: [
          ...data.items,
          { product_id: '', quantity: 1, ...(costField ? { [costField]: '' } : {}) }
        ]
      })}>
        + Add Product
      </button>
    </>
  );

  const heading = (title, subtitle) => (
    <header className="topbar">
      <div>
        <h1>{title}</h1>
        <p>{subtitle}</p>
      </div>
    </header>
  );

  const card = content => (
    <section className="content-card">{content}</section>
  );

  const pages = [
    'Dashboard', 'Products', 'Warehouses', 'Inventory', 'Purchases',
    'Sales', 'Stock Transfers', 'Vendors', 'Customers',
    'Damaged Stock', 'Stock Adjustments', 'Reports'
  ];

  return (
    <div className="app">

      <aside className="sidebar">
        <h2>📦 SmartStock</h2>
        <nav>
          {pages.map(p => (
            <a
              key={p}
              onClick={() => {
                setPage(p);
                setShowForm(false);
                loadData();
              }}
              style={{
                cursor: 'pointer',
                display: 'block',
                background: page === p ? '#34495e' : 'transparent'
              }}
            >
              {p}
            </a>
          ))}
        </nav>
      </aside>

      <main className="main-content">
        {error && <p style={{ color: 'red' }}>{error}</p>}

        {/* DASHBOARD */}
        {page === 'Dashboard' && <>
          {heading('Dashboard', 'Warehouse Management System')}
          <section className="stats-grid">
            {[
              ['Total Products', summary.total_products],
              ['Total Warehouses', summary.total_warehouses],
              ['Total Stock', summary.total_available_stock],
              ['Low Stock Alerts', summary.low_stock_products]
            ].map(([title, number]) => (
              <div className="stat-card" key={title}>
                <h3>{title}</h3>
                <h2>{number ?? 'Loading...'}</h2>
              </div>
            ))}
          </section>
          {card(<>
            <h2>Warehouse Overview</h2>
            {table(
              ['ID', 'Warehouse', 'Location'],
              warehouses.map(w => [w.warehouse_id, w.warehouse_name, w.location])
            )}
          </>)}
        </>}

        {/* PRODUCTS */}
        {page === 'Products' && <>
          {heading('Products', 'Manage your products')}
          {card(<>
            <button onClick={() => setShowForm(!showForm)}>+ Add Product</button>
            {showForm && <form className="product-form" onSubmit={addProduct}>
              {input(productForm, setProductForm, 'product_name', 'Product Name')}
              {input(productForm, setProductForm, 'sku', 'SKU')}
              {input(productForm, setProductForm, 'category', 'Category')}
              {input(productForm, setProductForm, 'barcode', 'Barcode')}
              {input(productForm, setProductForm, 'unit_price', 'Unit Price', 'number')}
              {input(productForm, setProductForm, 'reorder_level', 'Reorder Level', 'number')}
              <textarea
                placeholder="Description"
                value={productForm.description}
                onChange={e => setProductForm({
                  ...productForm, description: e.target.value
                })}
              />
              <button>Save Product</button>
            </form>}
            <h2>Product List</h2>
            {table(
              ['ID', 'Name', 'SKU', 'Category', 'Price'],
              products.map(p => [
                p.product_id, p.product_name, p.sku, p.category,
                `₹${p.unit_price}`
              ])
            )}
          </>)}
        </>}

        {/* WAREHOUSES */}
        {page === 'Warehouses' && <>
          {heading('Warehouses', 'Manage warehouse locations')}
          {card(<>
            <button onClick={() => setShowForm(!showForm)}>+ Add Warehouse</button>
            {showForm && <form className="product-form" onSubmit={addWarehouse}>
              {input(form, setForm, 'warehouse_name', 'Warehouse Name')}
              {input(form, setForm, 'location', 'Location')}
              <button>Save Warehouse</button>
            </form>}
            {table(
              ['ID', 'Warehouse Name', 'Location'],
              warehouses.map(w => [w.warehouse_id, w.warehouse_name, w.location])
            )}
          </>)}
        </>}

        {/* INVENTORY */}
        {page === 'Inventory' && <>
          {heading('Inventory', 'Available stock by warehouse')}
          {card(<>
            <button onClick={loadData}>Refresh Inventory</button>
            {table(
              ['Product ID', 'Product', 'SKU', 'Warehouse', 'Available Stock'],
              inventory.map(i => [
                i.product_id, i.product_name, i.sku,
                i.warehouse_name, i.available_stock
              ])
            )}
          </>)}
        </>}

        {/* PURCHASES */}
        {page === 'Purchases' && <>
          {heading('Purchases', 'Record incoming stock')}
          {card(<>
            <form className="product-form" onSubmit={addPurchase}>
              <h2>New Purchase</h2>
              <select
                value={purchase.vendor_id}
                onChange={e => setPurchase({ ...purchase, vendor_id: e.target.value })}
              >
                <option value="">Select Vendor (Optional)</option>
                {vendors.map(v => (
                  <option key={v.vendor_id} value={v.vendor_id}>{v.vendor_name}</option>
                ))}
              </select>
              {warehouseSelect(purchase, setPurchase, 'warehouse_id')}
              {itemRows(purchase, setPurchase, 'unit_cost')}
              <button type="submit">Save Purchase</button>
            </form>
          </>)}
        </>}

        {/* SALES */}
        {page === 'Sales' && <>
          {heading('Sales', 'Record customer sales')}
          {card(<form className="product-form" onSubmit={addSale}>
            <h2>New Sale</h2>
            <select
              value={sale.customer_id}
              onChange={e => setSale({ ...sale, customer_id: e.target.value })}
            >
              <option value="">Select Customer (Optional)</option>
              {customers.map(c => (
                <option key={c.customer_id} value={c.customer_id}>{c.customer_name}</option>
              ))}
            </select>
            {warehouseSelect(sale, setSale, 'warehouse_id')}
            {itemRows(sale, setSale, 'unit_price')}
            <button type="submit">Save Sale</button>
          </form>)}
        </>}

        {/* STOCK TRANSFERS */}
        {page === 'Stock Transfers' && <>
          {heading('Stock Transfers', 'Move stock between warehouses')}
          {card(<form className="product-form" onSubmit={addTransfer}>
            <h2>New Stock Transfer</h2>
            {warehouseSelect(transfer, setTransfer, 'from_warehouse', 'From Warehouse')}
            {warehouseSelect(transfer, setTransfer, 'to_warehouse', 'To Warehouse')}
            {itemRows(transfer, setTransfer, null)}
            <button type="submit">Transfer Stock</button>
          </form>)}
        </>}

        {/* VENDORS */}
        {page === 'Vendors' && <>
          {heading('Vendors', 'Manage suppliers')}
          {card(<>
            <h2>Add Vendor</h2>
            <form className="product-form" onSubmit={addVendor}>
              {input(vendor, setVendor, 'vendor_name', 'Vendor Name')}
              {input(vendor, setVendor, 'contact_person', 'Contact Person')}
              {input(vendor, setVendor, 'phone', 'Phone')}
              {input(vendor, setVendor, 'email', 'Email', 'email')}
              {input(vendor, setVendor, 'address', 'Address')}
              <button>Save Vendor</button>
            </form>
            <h2>Vendor List</h2>
            {table(
              ['ID', 'Vendor', 'Contact Person', 'Phone', 'Email'],
              vendors.map(v => [
                v.vendor_id, v.vendor_name, v.contact_person, v.phone, v.email
              ])
            )}
          </>)}
        </>}

        {/* CUSTOMERS */}
        {page === 'Customers' && <>
          {heading('Customers', 'Manage customers')}
          {card(<>
            <h2>Add Customer</h2>
            <form className="product-form" onSubmit={addCustomer}>
              {input(customer, setCustomer, 'customer_name', 'Customer Name')}
              {input(customer, setCustomer, 'phone', 'Phone')}
              {input(customer, setCustomer, 'email', 'Email', 'email')}
              {input(customer, setCustomer, 'address', 'Address')}
              <button>Save Customer</button>
            </form>
            <h2>Customer List</h2>
            {table(
              ['ID', 'Customer', 'Phone', 'Email', 'Address'],
              customers.map(c => [
                c.customer_id, c.customer_name, c.phone, c.email, c.address
              ])
            )}
          </>)}
        </>}

        {/* DAMAGED STOCK */}
        {page === 'Damaged Stock' && <>
          {heading('Damaged Stock', 'Record damaged inventory')}
          {card(<form className="product-form" onSubmit={addDamage}>
            <h2>Report Damaged Stock</h2>
            {productSelect(damage, setDamage, 'product_id')}
            {warehouseSelect(damage, setDamage, 'warehouse_id')}
            {input(damage, setDamage, 'quantity', 'Damaged Quantity', 'number')}
            {input(damage, setDamage, 'reason', 'Reason for Damage')}
            <button type="submit">Save Damage Record</button>
          </form>)}
        </>}

        {/* STOCK ADJUSTMENTS */}
        {page === 'Stock Adjustments' && <>
          {heading('Stock Adjustments', 'Correct inventory quantities')}
          {card(<form className="product-form" onSubmit={addAdjustment}>
            <h2>New Stock Adjustment</h2>
            {productSelect(adjustment, setAdjustment, 'product_id')}
            {warehouseSelect(adjustment, setAdjustment, 'warehouse_id')}
            <input
              type="number"
              placeholder="Quantity Change (+ or -)"
              value={adjustment.quantity_change}
              onChange={e => setAdjustment({
                ...adjustment, quantity_change: e.target.value
              })}
              required
            />
            <p>Use a positive number to add stock and a negative number to remove stock.</p>
            {input(adjustment, setAdjustment, 'reason', 'Reason')}
            <button type="submit">Save Adjustment</button>
          </form>)}
        </>}

        {/* REPORTS */}
        {page === 'Reports' && <>
          {heading('Reports', 'Business and inventory reports')}
          <section className="stats-grid">
            {[
              ['Products', summary.total_products],
              ['Warehouses', summary.total_warehouses],
              ['Available Units', summary.total_available_stock],
              ['Purchase Amount', `₹${summary.total_purchase_amount ?? 0}`],
              ['Sales Amount', `₹${summary.total_sales_amount ?? 0}`],
              ['Damaged Quantity', summary.total_damaged_quantity],
              ['Low Stock Items', summary.low_stock_products]
            ].map(([title, value]) => (
              <div className="stat-card" key={title}>
                <h3>{title}</h3>
                <h2>{value ?? 0}</h2>
              </div>
            ))}
          </section>

          {card(<>
            <h2>Low Stock Report</h2>
            {table(
              ['Product', 'Warehouse', 'Available Stock'],
              lowStock.map(i => [
                i.product_name, i.warehouse_name, i.available_stock
              ])
            )}
          </>)}

          {card(<>
            <h2>Recent Stock Transactions</h2>
            {table(
              ['Date', 'Product', 'Warehouse', 'Movement', 'Quantity'],
              transactions.map(t => [
                t.created_at, t.product_name, t.warehouse_name,
                t.movement_type, t.quantity
              ])
            )}
          </>)}
        </>}
      </main>
    </div>
  );
}

export default App;