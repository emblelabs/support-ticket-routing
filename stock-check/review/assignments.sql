SELECT l.request, l.route, l.task AS branch_task, r.activity AS review_task,
       u.login AS owner, l.warehouse_id IS NOT NULL AS branch_selected,
       l.price_myr IS NOT NULL AS priced, l.reply IS NOT NULL AS reply_saved
FROM desk_log l
LEFT JOIN review_link r ON r.request = l.request
LEFT JOIN mail_activity a ON a.id = COALESCE(r.activity, l.task)
LEFT JOIN res_users u ON u.id = a.user_id
WHERE l.request LIKE 'C%'
ORDER BY l.request;
