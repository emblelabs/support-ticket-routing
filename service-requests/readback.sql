-- Separate connection after each commit. Compare every task, even closed children.
SELECT :'policy' AS policy, :'stage' AS stage, task.name AS report,
       task.id AS task_id, task.parent_id, task.state
FROM project_task task JOIN project_project project ON project.id = task.project_id
WHERE project.name->>'en_US' = 'Service reports'
ORDER BY task.name;
