SELECT l.id AS opportunity, p.ref AS account, p.name AS display_name,
       a.id AS activity, a.summary AS summary
  FROM crm_lead AS l
  JOIN res_partner AS p ON p.id = l.partner_id
  LEFT JOIN mail_activity AS a ON a.res_model = 'crm.lead' AND a.res_id = l.id
 ORDER BY l.id, a.id;
