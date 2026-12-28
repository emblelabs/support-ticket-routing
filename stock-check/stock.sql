SELECT w.code AS branch,p.default_code AS sku,q.quantity AS on_hand,
       q.reserved_quantity AS reserved,q.quantity-q.reserved_quantity AS free,
       i.fixed_price AS price,c.name AS currency, coalesce(m.state,'') AS hold_state
FROM stock_warehouse w
JOIN stock_quant q ON q.location_id=w.lot_stock_id
JOIN product_product p ON p.id=q.product_id
JOIN product_pricelist l ON l.name->>'en_US'=w.code
JOIN res_currency c ON c.id=l.currency_id
JOIN product_pricelist_item i ON i.pricelist_id=l.id AND i.product_id=p.id
LEFT JOIN stock_move m ON m.location_id=w.lot_stock_id AND m.product_id=p.id
WHERE w.code IN ('JYA','IND') AND p.default_code='PL20'
ORDER BY branch
