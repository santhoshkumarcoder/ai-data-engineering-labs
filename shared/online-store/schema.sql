-- Online store schema. The comments matter: the AI projects read them as documentation.
DROP SCHEMA IF EXISTS store CASCADE;
CREATE SCHEMA store;
SET search_path TO store;

CREATE TABLE customers (
    customer_id  integer PRIMARY KEY,
    full_name    text NOT NULL,
    email        text NOT NULL UNIQUE,
    city         text NOT NULL,
    country      text NOT NULL,
    segment      text NOT NULL CHECK (segment IN ('consumer', 'small business', 'corporate')),
    signed_up_on date NOT NULL
);

CREATE TABLE products (
    product_id   integer PRIMARY KEY,
    product_name text NOT NULL UNIQUE,
    category     text NOT NULL,
    list_price   numeric(10, 2) NOT NULL CHECK (list_price > 0),
    unit_cost    numeric(10, 2) NOT NULL CHECK (unit_cost > 0)
);

CREATE TABLE orders (
    order_id     integer PRIMARY KEY,
    customer_id  integer NOT NULL REFERENCES customers,
    ordered_at   timestamp NOT NULL,
    status       text NOT NULL CHECK (status IN ('delivered', 'shipped', 'processing', 'cancelled')),
    channel      text NOT NULL CHECK (channel IN ('web', 'mobile app', 'marketplace')),
    shipping_fee numeric(10, 2) NOT NULL CHECK (shipping_fee >= 0)
);

CREATE TABLE order_items (
    order_id     integer NOT NULL REFERENCES orders,
    line_no      integer NOT NULL,
    product_id   integer NOT NULL REFERENCES products,
    quantity     integer NOT NULL CHECK (quantity > 0),
    unit_price   numeric(10, 2) NOT NULL,
    discount_pct numeric(5, 2) NOT NULL DEFAULT 0 CHECK (discount_pct BETWEEN 0 AND 100),
    PRIMARY KEY (order_id, line_no)
);

CREATE TABLE returns (
    return_id     integer PRIMARY KEY,
    order_id      integer NOT NULL,
    line_no       integer NOT NULL,
    returned_on   date NOT NULL,
    quantity      integer NOT NULL CHECK (quantity > 0),
    reason        text NOT NULL,
    refund_amount numeric(10, 2) NOT NULL,
    FOREIGN KEY (order_id, line_no) REFERENCES order_items
);

CREATE INDEX ON orders (customer_id);
CREATE INDEX ON orders (ordered_at);
CREATE INDEX ON order_items (product_id);
CREATE INDEX ON returns (order_id, line_no);

COMMENT ON TABLE customers IS 'One row per registered customer.';
COMMENT ON TABLE products IS 'Product catalogue.';
COMMENT ON TABLE orders IS 'One row per order. Cancelled orders stay in the table and must be left out of sales figures.';
COMMENT ON TABLE order_items IS 'Products within an order. Revenue = quantity * unit_price * (1 - discount_pct / 100), excluding cancelled orders. Revenue does not include shipping fees and is before returns.';
COMMENT ON TABLE returns IS 'Returned order lines. Join to order_items on order_id and line_no.';
COMMENT ON COLUMN customers.segment IS 'consumer, small business or corporate';
COMMENT ON COLUMN products.unit_cost IS 'What the store pays for one unit. Gross profit = revenue - quantity * unit_cost.';
COMMENT ON COLUMN products.list_price IS 'Current price. For sales use order_items.unit_price, the price actually charged.';
COMMENT ON COLUMN orders.status IS 'delivered, shipped, processing or cancelled';
COMMENT ON COLUMN orders.channel IS 'web, mobile app or marketplace';
COMMENT ON COLUMN order_items.discount_pct IS 'Discount as a percentage from 0 to 100';
COMMENT ON COLUMN returns.reason IS 'damaged, wrong item, not as described, changed mind or arrived late';
COMMENT ON COLUMN returns.refund_amount IS 'Amount refunded to the customer';
