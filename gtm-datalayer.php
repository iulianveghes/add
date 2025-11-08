<?php
/**
 * Plugin Name: GTM DataLayer for WooCommerce
 * Plugin URI: https://github.com/iulianveghes/wordpress-gtm-datalayer-addon
 * Description: Complete Google Tag Manager integration with WooCommerce data layer, automatic GTM installation, and Google Analytics configuration.
 * Version: 1.0.0
 * Author: Your Name
 * Author URI: https://github.com/iulianveghes
 * License: GPL v2 or later
 * License URI: https://www.gnu.org/licenses/gpl-2.0.html
 * Text Domain: gtm-datalayer
 * Domain Path: /languages
 * Requires at least: 5.8
 * Requires PHP: 7.4
 * WC requires at least: 5.0
 * WC tested up to: 8.0
 */

// If this file is called directly, abort.
if (!defined('WPINC')) {
    die;
}

// Define plugin constants
define('GTM_DATALAYER_VERSION', '1.0.0');
define('GTM_DATALAYER_PLUGIN_DIR', plugin_dir_path(__FILE__));
define('GTM_DATALAYER_PLUGIN_URL', plugin_dir_url(__FILE__));
define('GTM_DATALAYER_PLUGIN_BASENAME', plugin_basename(__FILE__));

/**
 * Check if WooCommerce is active
 */
function gtm_datalayer_check_woocommerce() {
    if (!class_exists('WooCommerce')) {
        add_action('admin_notices', 'gtm_datalayer_woocommerce_missing_notice');
        deactivate_plugins(plugin_basename(__FILE__));
        return false;
    }
    return true;
}

/**
 * Admin notice for missing WooCommerce
 */
function gtm_datalayer_woocommerce_missing_notice() {
    ?>
    <div class="error">
        <p><?php _e('GTM DataLayer for WooCommerce requires WooCommerce to be installed and active.', 'gtm-datalayer'); ?></p>
    </div>
    <?php
}

/**
 * The code that runs during plugin activation.
 */
function activate_gtm_datalayer() {
    require_once GTM_DATALAYER_PLUGIN_DIR . 'includes/class-gtm-datalayer-activator.php';
    GTM_DataLayer_Activator::activate();
}

/**
 * The code that runs during plugin deactivation.
 */
function deactivate_gtm_datalayer() {
    require_once GTM_DATALAYER_PLUGIN_DIR . 'includes/class-gtm-datalayer-deactivator.php';
    GTM_DataLayer_Deactivator::deactivate();
}

register_activation_hook(__FILE__, 'activate_gtm_datalayer');
register_deactivation_hook(__FILE__, 'deactivate_gtm_datalayer');

/**
 * The core plugin class
 */
require GTM_DATALAYER_PLUGIN_DIR . 'includes/class-gtm-datalayer.php';

/**
 * Begins execution of the plugin.
 */
function run_gtm_datalayer() {
    if (gtm_datalayer_check_woocommerce()) {
        $plugin = new GTM_DataLayer();
        $plugin->run();
    }
}

add_action('plugins_loaded', 'run_gtm_datalayer');
