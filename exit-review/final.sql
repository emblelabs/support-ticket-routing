SELECT :'trial' AS trial, p.ref AS account, u.login AS lead_owner,
       (SELECT active::int FROM res_users WHERE login='early') AS departing_user_active,
       (SELECT count(*) FROM mail_activity WHERE id=1) AS original_id_rows,
       a.id AS task_id, a.active::int AS open, t.login AS task_owner, a.summary,
       (SELECT count(*) FROM mail_message m WHERE m.model='crm.lead' AND m.res_id=l.id
         AND m.mail_activity_type_id IS NOT NULL) AS activity_notes,
       (SELECT count(*) FROM mail_message m WHERE m.model='crm.lead' AND m.res_id=l.id
         AND m.mail_activity_type_id IS NOT NULL
         AND m.body LIKE '%Checked the approved price for sales#24%') AS feedback_matches,
       (SELECT count(*) FROM mail_mail) AS outbound
  FROM crm_lead l JOIN res_partner p ON p.id=l.partner_id
  LEFT JOIN res_users u ON u.id=l.user_id
  LEFT JOIN mail_activity a ON a.res_model='crm.lead' AND a.res_id=l.id
  LEFT JOIN res_users t ON t.id=a.user_id
 ORDER BY p.ref, a.id;
