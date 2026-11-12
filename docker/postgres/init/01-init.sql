\getenv web_app_user WEB_APP_USER
\getenv web_app_password WEB_APP_PASSWORD
\getenv recommendation_db_name RECOMMENDATION_DB_NAME


CREATE USER :"web_app_user"
    WITH PASSWORD :'web_app_password';

CREATE DATABASE :"recommendation_db_name"
    OWNER :"web_app_user";
