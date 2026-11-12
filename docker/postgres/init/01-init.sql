\getenv movies_db_name MOVIES_DB_NAME
\getenv ratings_db_name RATINGS_DB_NAME
\getenv genres_db_name GENRES_DB_NAME
\getenv users_db_name USERS_DB_NAME
\getenv recommendations_db_name RECOMMENDATIONS_DB_NAME
\getenv users_data_db USERS_DATA_DB

\getenv web_app_user WEB_APP_USER
\getenv web_app_password WEB_APP_PASSWORD

\getenv mlflow_db_name MLFLOW_DB_NAME
\getenv mlflow_user MLFLOW_USER
\getenv mlflow_password MLFLOW_PASSWORD

-- Web Application Tables
CREATE USER :"web_app_user"
    WITH PASSWORD :'web_app_password';

CREATE DATABASE :"movies_db_name"
    OWNER :"web_app_user";

CREATE DATABASE :"ratings_db_name"
    OWNER :"web_app_user";

CREATE DATABASE :"genres_db_name"
    OWNER :"web_app_user";

CREATE DATABASE :"users_db_name"
    OWNER :"web_app_user";

CREATE DATABASE :"users_data_db"
    OWNER :"web_app_user";

CREATE DATABASE :"recommendations_db_name"
    OWNER :"web_app_user";

-- MLflow Tables
CREATE USER :"mlflow_user" WITH PASSWORD :"mlflow_password";
CREATE DATABASE :"mlflow_db_name" OWNER :"mlflow_user";