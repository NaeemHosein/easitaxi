CREATE TABLE IF NOT EXISTS user (
  user_id INTEGER PRIMARY KEY AUTOINCREMENT,
  first_name TEXT NOT NULL,
  last_name TEXT NOT NULL,
  email TEXT NOT NULL UNIQUE,
  password_hash TEXT NOT NULL,
  phone TEXT UNIQUE,
  address TEXT NULL,
  role TEXT NOT NULL CHECK (role IN ('Customer', 'Driver', 'Administrator'))

  
);

CREATE TABLE IF NOT EXISTS booking (
    booking_id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER NOT NULL REFERENCES user(user_id),
    driver_id INTEGER REFERENCES user(user_id),
    pick_up TEXT NOT NULL,
    drop_off TEXT NOT NULL,
    start_datetime TEXT NOT NULL,
    status TEXT NOT NULL
        DEFAULT 'Pending Driver Assignment'
        CHECK (
            status IN (
                'Pending Driver Assignment',
                'Driver Assigned',
                'Cancelled',
                'Completed'
            )
        )

);

INSERT OR IGNORE INTO user (first_name, last_name, email, password_hash, phone, address, role) VALUES
    ('Admin', 'One', 'admin1@gmail.com', '$2b$12$K1lMozTSIBRjG9h7RrS2tur.FAgH8xQSmSH1M3dJllG4.7.5Vy/QS', '+18685550001', NULL, 'Administrator'),
    ('Admin', 'Two', 'admin2@gmail.com', '$2b$12$ywfJc4RTlfUjXlGnlQiovOQgiVbV8HlpmBk9SIcUHdrYD0h8uVAwq', '+18685550002', NULL, 'Administrator'),
    ('Admin', 'Three', 'admin3@gmail.com', '$2b$12$7mstebEcnIxtcnMz1QRkheX.stkdwj7HdLthXv2lLEGsrUDOtbUb6', '+18685550003', NULL, 'Administrator'),
    ('Admin', 'Four', 'admin4@gmail.com', '$2b$12$pELFF1l6aMfWOpudfeFi2.CWfc5CzLYDUYNif7ty030OfipnVxDju', '+18685550004', NULL, 'Administrator'),
    ('Admin', 'Five', 'admin5@gmail.com', '$2b$12$f9NlOFcQgUNvJqXy2GVTe.yKjPz0rqFW7.yWDm8YfCUfQr2ymReLS', '+18685550005', NULL, 'Administrator'),
    ('John', 'Williams', 'driver1@gmail.com', '$2b$12$7X8zLl/QCVdHu7SWo2h0RONP4RpORCXY1228zecBqMxp.mu7kWxyy', '+18685550006', NULL, 'Driver'),
    ('Michael', 'Brown', 'driver2@gmail.com', '$2b$12$F/BCx5eudtRWPlrpymEq3erRgcC9z9rtqKd8YakhRGiVtFvvFFOx6', '+18685550007', NULL, 'Driver'),
    ('David', 'Joseph', 'driver3@gmail.com', '$2b$12$2BrKTQ3By./0ZP4NDbE/.OjV3LsAXSt62ZrpBuqz.Hce3QPDuTXWC', '+18685550008', NULL, 'Driver'),
    ('Daniel', 'Thomas', 'driver4@gmail.com', '$2b$12$OJFkVqBFKl0ebYSx1/vzXu0guCiLdL6jgZAk7Ojg920I63FQaq9Fi', '+18685550009', NULL, 'Driver'),
    ('Ryan', 'James', 'driver5@gmail.com', '$2b$12$C4P//kvlGiQhC3yQMS26BOaRi4HcwXtIgOlvBT95ZZN3QqSCDDQc2', '+18685550010', NULL, 'Driver'),
    ('Alex', 'Smith', 'customer1@gmail.com', '$2b$12$Q7dQ3wyDzn3dJHatEHbbau7DVP/h78cV2cJjJngDWx2ywLhSqnM0m', '+18685550011', 'Port of Spain', 'Customer'),
    ('Sarah', 'Williams', 'customer2@gmail.com', '$2b$12$HOBqKnui/YR8tvaLcVWw/Oq/hWyud/uzVee92osiwmsXSOv0XP45W', '+18685550012', 'San Fernando', 'Customer'),
    ('Joshua', 'Joseph', 'customer3@gmail.com', '$2b$12$TNQul4Zef7n69ncjhiCfvuA24qG2sS2qzcSyQrU/B3FRUDQSQcnPi', '+18685550013', 'Chaguanas', 'Customer'),
    ('Emily', 'Thomas', 'customer4@gmail.com', '$2b$12$68HDJWwGWDl8sQml4YTXmOmCsRMQTzYE8fY16WMwDiOUoKVN9oJ3W', '+18685550014', 'Arima', 'Customer'),
    ('Matthew', 'James', 'customer5@gmail.com', '$2b$12$KFp8juYdTE100EwelLMKze/URTWK3BQWe4Ckr7h7IJKtWIUPbXlqK', '+18685550015', 'Couva', 'Customer');

