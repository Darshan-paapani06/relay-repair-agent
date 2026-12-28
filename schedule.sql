SELECT t.name AS technician, s.hour, c.name AS customer, v.status
FROM schedule s JOIN technicians t ON t.id=s.tech
JOIN visits v ON v.id=s.visit_id JOIN customers c ON c.id=v.customer_id
WHERE s.visit_day=(now() AT TIME ZONE 'Asia/Kolkata')::date + 1
ORDER BY t.name,s.hour;
