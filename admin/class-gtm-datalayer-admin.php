<?php
/**
 * The admin-specific functionality of the plugin.
 */

if (!defined('ABSPATH')) {
    exit;
}

class GTM_DataLayer_Admin {

    private $plugin_name;
    private $version;

    public function __construct($plugin_name, $version) {
        $this->plugin_name = $plugin_name;
        $this->version = $version;
    }

    /**
     * Enqueue admin styles
     */
    public function enqueue_styles() {
        wp_enqueue_style(
            $this->plugin_name,
            GTM_DATALAYER_PLUGIN_URL . 'admin/css/gtm-datalayer-admin.css',
            array(),
            $this->version,
            'all'
        );
    }

    /**
     * Enqueue admin scripts
     */
    public function enqueue_scripts() {
        wp_enqueue_script(
            $this->plugin_name,
            GTM_DATALAYER_PLUGIN_URL . 'admin/js/gtm-datalayer-admin.js',
            array('jquery'),
            $this->version,
            false
        );
    }

    /**
     * Add options page to admin menu
     */
    public function add_plugin_admin_menu() {
        add_menu_page(
            __('GTM DataLayer', 'gtm-datalayer'),
            __('GTM DataLayer', 'gtm-datalayer'),
            'manage_options',
            'gtm-datalayer',
            array($this, 'display_plugin_admin_page'),
            'dashicons-chart-line',
            56
        );
    }

    /**
     * Add settings action link to the plugins page.
     */
    public function add_action_links($links) {
        $settings_link = array(
            '<a href="' . admin_url('admin.php?page=gtm-datalayer') . '">' . __('Settings', 'gtm-datalayer') . '</a>',
        );
        return array_merge($settings_link, $links);
    }

    /**
     * Register settings
     */
    public function register_settings() {
        register_setting(
            'gtm_datalayer_options_group',
            'gtm_datalayer_options',
            array($this, 'validate_options')
        );

        // GTM Configuration Section
        add_settings_section(
            'gtm_config_section',
            __('Google Tag Manager Configuration', 'gtm-datalayer'),
            array($this, 'gtm_config_section_callback'),
            'gtm-datalayer'
        );

        add_settings_field(
            'gtm_id',
            __('GTM Container ID', 'gtm-datalayer'),
            array($this, 'gtm_id_callback'),
            'gtm-datalayer',
            'gtm_config_section'
        );

        add_settings_field(
            'ga_measurement_id',
            __('GA4 Measurement ID', 'gtm-datalayer'),
            array($this, 'ga_measurement_id_callback'),
            'gtm-datalayer',
            'gtm_config_section'
        );

        // Enhanced Ecommerce Section (only if WooCommerce is active)
        if (gtm_datalayer_is_woocommerce_active()) {
            add_settings_section(
                'ecommerce_section',
                __('Enhanced Ecommerce Settings', 'gtm-datalayer'),
                array($this, 'ecommerce_section_callback'),
                'gtm-datalayer'
            );

            add_settings_field(
                'enable_enhanced_ecommerce',
                __('Enable Enhanced Ecommerce', 'gtm-datalayer'),
                array($this, 'enable_enhanced_ecommerce_callback'),
                'gtm-datalayer',
                'ecommerce_section'
            );
        }

        // Events Section
        add_settings_section(
            'events_section',
            __('DataLayer Events', 'gtm-datalayer'),
            array($this, 'events_section_callback'),
            'gtm-datalayer'
        );

        // Define events based on WooCommerce availability
        $events = array(
            'page_view' => __('Page View', 'gtm-datalayer'),
        );

        // Add WooCommerce events only if WooCommerce is active
        if (gtm_datalayer_is_woocommerce_active()) {
            $events = array_merge($events, array(
                'product_view' => __('Product View (WooCommerce)', 'gtm-datalayer'),
                'add_to_cart' => __('Add to Cart (WooCommerce)', 'gtm-datalayer'),
                'remove_from_cart' => __('Remove from Cart (WooCommerce)', 'gtm-datalayer'),
                'begin_checkout' => __('Begin Checkout (WooCommerce)', 'gtm-datalayer'),
                'purchase' => __('Purchase (WooCommerce)', 'gtm-datalayer'),
                'product_impression' => __('Product Impression (WooCommerce)', 'gtm-datalayer'),
                'product_click' => __('Product Click (WooCommerce)', 'gtm-datalayer'),
            ));
        }

        foreach ($events as $event_key => $event_label) {
            add_settings_field(
                'event_' . $event_key,
                $event_label,
                array($this, 'event_checkbox_callback'),
                'gtm-datalayer',
                'events_section',
                array('event_key' => $event_key, 'event_label' => $event_label)
            );
        }

        // Advanced Settings Section
        add_settings_section(
            'advanced_section',
            __('Advanced Settings', 'gtm-datalayer'),
            array($this, 'advanced_section_callback'),
            'gtm-datalayer'
        );

        add_settings_field(
            'track_user_id',
            __('Track User ID', 'gtm-datalayer'),
            array($this, 'track_user_id_callback'),
            'gtm-datalayer',
            'advanced_section'
        );

        add_settings_field(
            'enable_debug_mode',
            __('Enable Debug Mode', 'gtm-datalayer'),
            array($this, 'enable_debug_mode_callback'),
            'gtm-datalayer',
            'advanced_section'
        );
    }

    /**
     * Validate options
     */
    public function validate_options($input) {
        $validated = array();

        // Validate GTM ID
        if (isset($input['gtm_id'])) {
            $gtm_id = sanitize_text_field($input['gtm_id']);
            if (preg_match('/^GTM-[A-Z0-9]+$/', $gtm_id) || empty($gtm_id)) {
                $validated['gtm_id'] = $gtm_id;
            } else {
                add_settings_error(
                    'gtm_datalayer_options',
                    'invalid_gtm_id',
                    __('Invalid GTM Container ID format. It should be like GTM-XXXXXX', 'gtm-datalayer')
                );
            }
        }

        // Validate GA Measurement ID
        if (isset($input['ga_measurement_id'])) {
            $ga_id = sanitize_text_field($input['ga_measurement_id']);
            if (preg_match('/^G-[A-Z0-9]+$/', $ga_id) || empty($ga_id)) {
                $validated['ga_measurement_id'] = $ga_id;
            } else {
                add_settings_error(
                    'gtm_datalayer_options',
                    'invalid_ga_id',
                    __('Invalid GA4 Measurement ID format. It should be like G-XXXXXXXXXX', 'gtm-datalayer')
                );
            }
        }

        // Validate checkboxes
        $validated['enable_enhanced_ecommerce'] = isset($input['enable_enhanced_ecommerce']) ? true : false;
        $validated['track_user_id'] = isset($input['track_user_id']) ? true : false;
        $validated['enable_debug_mode'] = isset($input['enable_debug_mode']) ? true : false;

        // Validate events
        $events = array('page_view', 'product_view', 'add_to_cart', 'remove_from_cart', 'begin_checkout', 'purchase', 'product_impression', 'product_click');
        $validated['datalayer_events'] = array();

        foreach ($events as $event) {
            $validated['datalayer_events'][$event] = isset($input['datalayer_events'][$event]) ? true : false;
        }

        return $validated;
    }

    /**
     * Display the plugin admin page
     */
    public function display_plugin_admin_page() {
        ?>
        <div class="wrap">
            <h1><?php echo esc_html(get_admin_page_title()); ?></h1>

            <div class="gtm-datalayer-admin-container">
                <div class="gtm-datalayer-main">
                    <form method="post" action="options.php">
                        <?php
                        settings_fields('gtm_datalayer_options_group');
                        do_settings_sections('gtm-datalayer');
                        submit_button();
                        ?>
                    </form>
                </div>

                <div class="gtm-datalayer-sidebar">
                    <?php if (!gtm_datalayer_is_woocommerce_active()): ?>
                    <div class="gtm-datalayer-sidebar-box" style="border-left: 4px solid #00a0d2;">
                        <h3><?php _e('WooCommerce Not Detected', 'gtm-datalayer'); ?></h3>
                        <p><?php _e('The plugin is currently running in WordPress-only mode with basic page tracking.', 'gtm-datalayer'); ?></p>
                        <p><?php _e('Install and activate WooCommerce to enable enhanced ecommerce tracking features.', 'gtm-datalayer'); ?></p>
                    </div>
                    <?php endif; ?>

                    <div class="gtm-datalayer-sidebar-box">
                        <h3><?php _e('Quick Setup Guide', 'gtm-datalayer'); ?></h3>
                        <ol>
                            <li><?php _e('Create a Google Tag Manager account at tagmanager.google.com', 'gtm-datalayer'); ?></li>
                            <li><?php _e('Create a new container for your website', 'gtm-datalayer'); ?></li>
                            <li><?php _e('Copy your GTM Container ID (GTM-XXXXXX) and paste it above', 'gtm-datalayer'); ?></li>
                            <li><?php _e('Create a GA4 property in Google Analytics', 'gtm-datalayer'); ?></li>
                            <li><?php _e('Copy your GA4 Measurement ID (G-XXXXXXXXXX) and paste it above', 'gtm-datalayer'); ?></li>
                            <li><?php _e('Configure GA4 in GTM using the measurement ID', 'gtm-datalayer'); ?></li>
                            <li><?php _e('Enable the events you want to track', 'gtm-datalayer'); ?></li>
                            <li><?php _e('Save settings and test your tracking', 'gtm-datalayer'); ?></li>
                        </ol>
                    </div>

                    <div class="gtm-datalayer-sidebar-box">
                        <h3><?php _e('DataLayer Events', 'gtm-datalayer'); ?></h3>
                        <p><?php _e('This plugin automatically pushes the following events to the dataLayer:', 'gtm-datalayer'); ?></p>
                        <ul>
                            <li><code>pageView</code> - <?php _e('All pages', 'gtm-datalayer'); ?></li>
                            <?php if (gtm_datalayer_is_woocommerce_active()): ?>
                            <li><code>view_item</code> - <?php _e('Product views', 'gtm-datalayer'); ?></li>
                            <li><code>view_item_list</code> - <?php _e('Product listings', 'gtm-datalayer'); ?></li>
                            <li><code>add_to_cart</code> - <?php _e('Cart additions', 'gtm-datalayer'); ?></li>
                            <li><code>begin_checkout</code> - <?php _e('Checkout started', 'gtm-datalayer'); ?></li>
                            <li><code>purchase</code> - <?php _e('Completed orders', 'gtm-datalayer'); ?></li>
                            <?php endif; ?>
                        </ul>
                        <?php if (!gtm_datalayer_is_woocommerce_active()): ?>
                        <p><em><?php _e('Install WooCommerce to enable ecommerce events.', 'gtm-datalayer'); ?></em></p>
                        <?php endif; ?>
                    </div>

                    <div class="gtm-datalayer-sidebar-box">
                        <h3><?php _e('Testing', 'gtm-datalayer'); ?></h3>
                        <p><?php _e('Enable Debug Mode to see dataLayer pushes in the browser console.', 'gtm-datalayer'); ?></p>
                        <p><?php _e('Use GTM Preview Mode to test your setup before publishing.', 'gtm-datalayer'); ?></p>
                    </div>
                </div>
            </div>
        </div>
        <?php
    }

    // Section Callbacks
    public function gtm_config_section_callback() {
        echo '<p>' . __('Configure your Google Tag Manager and Google Analytics settings.', 'gtm-datalayer') . '</p>';
    }

    public function ecommerce_section_callback() {
        echo '<p>' . __('Configure enhanced ecommerce tracking for your WooCommerce store.', 'gtm-datalayer') . '</p>';
    }

    public function events_section_callback() {
        echo '<p>' . __('Select which events to track in the dataLayer.', 'gtm-datalayer') . '</p>';
    }

    public function advanced_section_callback() {
        echo '<p>' . __('Advanced configuration options.', 'gtm-datalayer') . '</p>';
    }

    // Field Callbacks
    public function gtm_id_callback() {
        $options = GTM_DataLayer_Settings::get_options();
        $value = isset($options['gtm_id']) ? $options['gtm_id'] : '';
        ?>
        <input type="text" name="gtm_datalayer_options[gtm_id]" value="<?php echo esc_attr($value); ?>"
               placeholder="GTM-XXXXXX" class="regular-text" />
        <p class="description"><?php _e('Enter your GTM Container ID (e.g., GTM-XXXXXX)', 'gtm-datalayer'); ?></p>
        <?php
    }

    public function ga_measurement_id_callback() {
        $options = GTM_DataLayer_Settings::get_options();
        $value = isset($options['ga_measurement_id']) ? $options['ga_measurement_id'] : '';
        ?>
        <input type="text" name="gtm_datalayer_options[ga_measurement_id]" value="<?php echo esc_attr($value); ?>"
               placeholder="G-XXXXXXXXXX" class="regular-text" />
        <p class="description"><?php _e('Enter your GA4 Measurement ID (e.g., G-XXXXXXXXXX). Configure this in GTM.', 'gtm-datalayer'); ?></p>
        <?php
    }

    public function enable_enhanced_ecommerce_callback() {
        $options = GTM_DataLayer_Settings::get_options();
        $checked = isset($options['enable_enhanced_ecommerce']) ? $options['enable_enhanced_ecommerce'] : true;
        ?>
        <label>
            <input type="checkbox" name="gtm_datalayer_options[enable_enhanced_ecommerce]"
                   value="1" <?php checked($checked, true); ?> />
            <?php _e('Enable enhanced ecommerce tracking', 'gtm-datalayer'); ?>
        </label>
        <?php
    }

    public function event_checkbox_callback($args) {
        $options = GTM_DataLayer_Settings::get_options();
        $event_key = $args['event_key'];
        $checked = isset($options['datalayer_events'][$event_key]) ? $options['datalayer_events'][$event_key] : true;
        ?>
        <label>
            <input type="checkbox" name="gtm_datalayer_options[datalayer_events][<?php echo esc_attr($event_key); ?>]"
                   value="1" <?php checked($checked, true); ?> />
            <?php _e('Track this event', 'gtm-datalayer'); ?>
        </label>
        <?php
    }

    public function track_user_id_callback() {
        $options = GTM_DataLayer_Settings::get_options();
        $checked = isset($options['track_user_id']) ? $options['track_user_id'] : false;
        ?>
        <label>
            <input type="checkbox" name="gtm_datalayer_options[track_user_id]"
                   value="1" <?php checked($checked, true); ?> />
            <?php _e('Include user ID in dataLayer (for logged-in users)', 'gtm-datalayer'); ?>
        </label>
        <p class="description"><?php _e('Ensure this complies with your privacy policy.', 'gtm-datalayer'); ?></p>
        <?php
    }

    public function enable_debug_mode_callback() {
        $options = GTM_DataLayer_Settings::get_options();
        $checked = isset($options['enable_debug_mode']) ? $options['enable_debug_mode'] : false;
        ?>
        <label>
            <input type="checkbox" name="gtm_datalayer_options[enable_debug_mode]"
                   value="1" <?php checked($checked, true); ?> />
            <?php _e('Log dataLayer pushes to browser console', 'gtm-datalayer'); ?>
        </label>
        <?php
    }
}
