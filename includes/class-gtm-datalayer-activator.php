<?php
/**
 * Fired during plugin activation
 */

if (!defined('ABSPATH')) {
    exit;
}

class GTM_DataLayer_Activator {

    /**
     * Activate the plugin
     */
    public static function activate() {
        // Set default options
        $default_options = array(
            'gtm_id' => '',
            'ga_measurement_id' => '',
            'enable_enhanced_ecommerce' => true,
            'track_user_id' => false,
            'enable_debug_mode' => false,
            'datalayer_events' => array(
                'page_view' => true,
                'product_view' => true,
                'add_to_cart' => true,
                'remove_from_cart' => true,
                'begin_checkout' => true,
                'purchase' => true,
                'product_impression' => true,
                'product_click' => true,
            ),
        );

        // Add default options if they don't exist
        if (!get_option('gtm_datalayer_options')) {
            add_option('gtm_datalayer_options', $default_options);
        }

        // Flush rewrite rules
        flush_rewrite_rules();
    }
}
