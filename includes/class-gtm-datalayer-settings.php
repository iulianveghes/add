<?php
/**
 * Settings and configuration handler
 */

if (!defined('ABSPATH')) {
    exit;
}

class GTM_DataLayer_Settings {

    /**
     * Get plugin options
     */
    public static function get_options() {
        return get_option('gtm_datalayer_options', array());
    }

    /**
     * Get a specific option
     */
    public static function get_option($key, $default = false) {
        $options = self::get_options();
        return isset($options[$key]) ? $options[$key] : $default;
    }

    /**
     * Update plugin options
     */
    public static function update_options($options) {
        return update_option('gtm_datalayer_options', $options);
    }

    /**
     * Check if GTM is enabled
     */
    public static function is_gtm_enabled() {
        $gtm_id = self::get_option('gtm_id', '');
        return !empty($gtm_id);
    }

    /**
     * Check if GA is enabled
     */
    public static function is_ga_enabled() {
        $ga_id = self::get_option('ga_measurement_id', '');
        return !empty($ga_id);
    }

    /**
     * Check if enhanced ecommerce is enabled
     */
    public static function is_enhanced_ecommerce_enabled() {
        return self::get_option('enable_enhanced_ecommerce', true);
    }

    /**
     * Check if a specific event is enabled
     */
    public static function is_event_enabled($event_name) {
        $events = self::get_option('datalayer_events', array());
        return isset($events[$event_name]) && $events[$event_name];
    }

    /**
     * Check if debug mode is enabled
     */
    public static function is_debug_mode() {
        return self::get_option('enable_debug_mode', false);
    }
}
