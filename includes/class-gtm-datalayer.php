<?php
/**
 * The core plugin class.
 */

if (!defined('ABSPATH')) {
    exit;
}

class GTM_DataLayer {

    /**
     * The loader that's responsible for maintaining and registering all hooks.
     */
    protected $loader;

    /**
     * The unique identifier of this plugin.
     */
    protected $plugin_name;

    /**
     * The current version of the plugin.
     */
    protected $version;

    /**
     * Define the core functionality of the plugin.
     */
    public function __construct() {
        $this->version = GTM_DATALAYER_VERSION;
        $this->plugin_name = 'gtm-datalayer';

        $this->load_dependencies();
        $this->define_admin_hooks();
        $this->define_public_hooks();
    }

    /**
     * Load the required dependencies for this plugin.
     */
    private function load_dependencies() {
        require_once GTM_DATALAYER_PLUGIN_DIR . 'includes/class-gtm-datalayer-loader.php';
        require_once GTM_DATALAYER_PLUGIN_DIR . 'includes/class-gtm-datalayer-settings.php';
        require_once GTM_DATALAYER_PLUGIN_DIR . 'includes/class-gtm-datalayer-frontend.php';

        // Only load WooCommerce integration if WooCommerce is active
        if (gtm_datalayer_is_woocommerce_active()) {
            require_once GTM_DATALAYER_PLUGIN_DIR . 'includes/class-gtm-datalayer-woocommerce.php';
        }

        require_once GTM_DATALAYER_PLUGIN_DIR . 'admin/class-gtm-datalayer-admin.php';

        $this->loader = new GTM_DataLayer_Loader();
    }

    /**
     * Register all of the hooks related to the admin area functionality.
     */
    private function define_admin_hooks() {
        $plugin_admin = new GTM_DataLayer_Admin($this->get_plugin_name(), $this->get_version());

        $this->loader->add_action('admin_enqueue_scripts', $plugin_admin, 'enqueue_styles');
        $this->loader->add_action('admin_enqueue_scripts', $plugin_admin, 'enqueue_scripts');
        $this->loader->add_action('admin_menu', $plugin_admin, 'add_plugin_admin_menu');
        $this->loader->add_action('admin_init', $plugin_admin, 'register_settings');

        // Add settings link on plugin page
        $plugin_basename = GTM_DATALAYER_PLUGIN_BASENAME;
        $this->loader->add_filter('plugin_action_links_' . $plugin_basename, $plugin_admin, 'add_action_links');
    }

    /**
     * Register all of the hooks related to the public-facing functionality.
     */
    private function define_public_hooks() {
        $plugin_frontend = new GTM_DataLayer_Frontend($this->get_plugin_name(), $this->get_version());

        // Frontend hooks (always active)
        $this->loader->add_action('wp_head', $plugin_frontend, 'insert_gtm_head', 1);
        $this->loader->add_action('wp_footer', $plugin_frontend, 'insert_gtm_body', 1);
        $this->loader->add_action('wp_enqueue_scripts', $plugin_frontend, 'enqueue_scripts');
        $this->loader->add_action('wp_footer', $plugin_frontend, 'add_base_datalayer', 5);

        // WooCommerce hooks (only if WooCommerce is active)
        if (gtm_datalayer_is_woocommerce_active()) {
            $plugin_woocommerce = new GTM_DataLayer_WooCommerce($this->get_plugin_name(), $this->get_version());

            $this->loader->add_action('wp_footer', $plugin_woocommerce, 'add_woocommerce_datalayer', 6);
            $this->loader->add_action('woocommerce_after_single_product', $plugin_woocommerce, 'product_detail_view');
            $this->loader->add_action('woocommerce_after_shop_loop_item', $plugin_woocommerce, 'product_impression');
            $this->loader->add_action('woocommerce_after_add_to_cart_button', $plugin_woocommerce, 'add_to_cart_tracking');
            $this->loader->add_action('woocommerce_before_checkout_form', $plugin_woocommerce, 'begin_checkout');
            $this->loader->add_action('woocommerce_thankyou', $plugin_woocommerce, 'purchase_complete');
        }
    }

    /**
     * Run the loader to execute all of the hooks with WordPress.
     */
    public function run() {
        $this->loader->run();
    }

    /**
     * The name of the plugin used to uniquely identify it.
     */
    public function get_plugin_name() {
        return $this->plugin_name;
    }

    /**
     * Retrieve the version number of the plugin.
     */
    public function get_version() {
        return $this->version;
    }
}
