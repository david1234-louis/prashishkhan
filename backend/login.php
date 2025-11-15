<?php
session_start(); // Start session for user authentication

// Enable error reporting for debugging (remove in production)
error_reporting(E_ALL);
ini_set('display_errors', 1);

// Database connection
$servername = "localhost"; // Replace with your server
$username = "your_db_username"; // Replace with your DB username
$password = "your_db_password"; // Replace with your DB password
$dbname = "your_database_name"; // Replace with your DB name

$conn = new mysqli($servername, $username, $password, $dbname);

// Check connection
if ($conn->connect_error) {
    die(json_encode(["success" => false, "message" => "Database connection failed."]));
}

// Function to verify password
function verifyPassword($inputPassword, $hashedPassword) {
    return password_verify($inputPassword, $hashedPassword);
}

// Logging function for debugging
function logAttempt($message) {
    $logFile = 'login_attempts.log'; // Ensure this file is writable
    file_put_contents($logFile, date('Y-m-d H:i:s') . " - " . $message . "\n", FILE_APPEND);
}

// Handle login form submission
if ($_SERVER["REQUEST_METHOD"] == "POST") {
    $inputUsername = trim($_POST['username']);
    $inputPassword = trim($_POST['password']);

    // Validate inputs
    if (empty($inputUsername) || empty($inputPassword)) {
        logAttempt("Failed: Empty username or password for username: $inputUsername");
        echo json_encode(["success" => false, "message" => "Username and password are required."]);
        exit;
    }

    // Prepare and execute query to fetch user (assuming an 'active' column for account status)
    $stmt = $conn->prepare("SELECT id, username, password, email, active FROM users WHERE username = ?");
    $stmt->bind_param("s", $inputUsername);
    $stmt->execute();
    $result = $stmt->get_result();

    if ($result->num_rows > 0) {
        $user = $result->fetch_assoc();
        
        // Check if account is active
        if ($user['active'] != 1) {
            logAttempt("Failed: Account inactive for username: $inputUsername");
            echo json_encode(["success" => false, "message" => "Account is inactive."]);
            exit;
        }
        
        // Verify password
        if (verifyPassword($inputPassword, $user['password'])) {
            // Successful login: Regenerate session ID for security
            session_regenerate_id(true);
            $_SESSION['user_id'] = $user['id'];
            $_SESSION['username'] = $user['username'];
            $_SESSION['email'] = $user['email'];

            // Update last_login timestamp
            $updateStmt = $conn->prepare("UPDATE users SET last_login = CURRENT_TIMESTAMP WHERE id = ?");
            $updateStmt->bind_param("i", $user['id']);
            if ($updateStmt->execute()) {
                logAttempt("Success: Login and update for username: $inputUsername");
                echo json_encode(["success" => true, "message" => "Login successful.", "redirect" => "dashboard.php"]); // Optional redirect
            } else {
                logAttempt("Error: Failed to update last_login for username: $inputUsername - " . $updateStmt->error);
                echo json_encode(["success" => false, "message" => "Login succeeded but database update failed."]);
            }
            $updateStmt->close();
        } else {
            logAttempt("Failed: Invalid password for username: $inputUsername");
            echo json_encode(["success" => false, "message" => "Invalid username or password."]);
        }
    } else {
        logAttempt("Failed: Username not found: $inputUsername");
        echo json_encode(["success" => false, "message" => "Invalid username or password."]);
    }

    $stmt->close();
} else {
    echo json_encode(["success" => false, "message" => "Invalid request method."]);
}

$conn->close();
?>