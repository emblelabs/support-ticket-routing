SELECT l.request, l.language, l.at_second, l.route, l.outcome,
       w.code AS warehouse, l.on_hand, l.reserved, l.free, l.price_myr,
       pl.name->>'en_US' AS price_list, l.reply, l.task, u.login AS assignee,
       a.summary, p.default_code AS sku, a.note AS question
FROM desk_log l FULL JOIN
     (SELECT * FROM mail_activity WHERE summary LIKE 'PL20 follow-up %') a ON l.task=a.id
LEFT JOIN stock_warehouse w ON l.warehouse_id=w.id
LEFT JOIN product_pricelist pl ON pl.id=l.list_id
LEFT JOIN res_users u ON u.id=a.user_id
LEFT JOIN product_product p ON a.res_model='product.template' AND p.product_tmpl_id=a.res_id
ORDER BY l.at_second,l.request;
