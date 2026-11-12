\getenv web_app_user WEB_APP_USER
\getenv web_app_password WEB_APP_PASSWORD
\getenv web_app_db_name WEB_APP_DB_NAME


CREATE USER :"web_app_user"
    WITH PASSWORD :'web_app_password';

CREATE DATABASE :"web_app_db_name"
    OWNER :"web_app_user";