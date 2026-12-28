SELECT :'policy' AS policy, p.ref AS account, u.login AS lead_owner,
       a.id AS activity_id, v.login AS activity_owner, a.summary,
       (SELECT COUNT(*) FROM mail_mail) AS outbound
  FROM crm_lead l JOIN res_partner p ON p.id = l.partner_id
  JOIN res_users u ON u.id = l.user_id
  LEFT JOIN mail_activity a ON a.res_model='crm.lead' AND a.res_id=l.id AND a.active
  LEFT JOIN res_users v ON v.id = a.user_id
 ORDER BY p.ref;
