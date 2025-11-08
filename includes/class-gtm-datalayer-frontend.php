<?php
/**
 * The public-facing functionality of the plugin.
 */

if (!defined('ABSPATH')) {
    exit;
}

class GTM_DataLayer_Frontend {

    private $plugin_name;
    private $version;

    public function __construct($plugin_name, $version) {
        $this->plugin_name = $plugin_name;
        $this->version = $version;
    }

    /**
     * Insert GTM code in head
     */
    public function insert_gtm_head() {
        if (!GTM_DataLayer_Settings::is_gtm_enabled()) {
            return;
        }

        $gtm_id = GTM_DataLayer_Settings::get_option('gtm_id');

        if (empty($gtm_id)) {
            return;
        }

        ?>
        <!-- Google Tag Manager -->
        <script>(function(w,d,s,l,i){w[l]=w[l]||[];w[l].push({'gtm.start':
        new Date().getTime(),event:'gtm.js'});var f=d.getElementsByTagName(s)[0],
        j=d.createElement(s),dl=l!='dataLayer'?'&l='+l:'';j.async=true;j.src=
        'https://www.googletagmanager.com/gtm.js?id='+i+dl;f.parentNode.insertBefore(j,f);
        })(window,document,'script','dataLayer','<?php echo esc_js($gtm_id); ?>');</script>
        <!-- End Google Tag Manager -->
        <?php
    }

    /**
     * Insert GTM noscript code in body
     */
    public function insert_gtm_body() {
        if (!GTM_DataLayer_Settings::is_gtm_enabled()) {
            return;
        }

        $gtm_id = GTM_DataLayer_Settings::get_option('gtm_id');

        if (empty($gtm_id)) {
            return;
        }

        ?>
        <!-- Google Tag Manager (noscript) -->
        <noscript><iframe src="https://www.googletagmanager.com/ns.html?id=<?php echo esc_attr($gtm_id); ?>"
        height="0" width="0" style="display:none;visibility:hidden"></iframe></noscript>
        <!-- End Google Tag Manager (noscript) -->
        <?php
    }

    /**
     * Enqueue frontend scripts
     */
    public function enqueue_scripts() {
        if (!GTM_DataLayer_Settings::is_gtm_enabled()) {
            return;
        }

        wp_enqueue_script(
            $this->plugin_name,
            GTM_DATALAYER_PLUGIN_URL . 'assets/js/gtm-datalayer-public.js',
            array('jquery'),
            $this->version,
            true
        );

        // Pass configuration to JavaScript
        wp_localize_script($this->plugin_name, 'gtmDataLayerConfig', array(
            'ajax_url' => admin_url('admin-ajax.php'),
            'debug_mode' => GTM_DataLayer_Settings::is_debug_mode(),
            'enhanced_ecommerce' => GTM_DataLayer_Settings::is_enhanced_ecommerce_enabled(),
            'woocommerce_active' => gtm_datalayer_is_woocommerce_active(),
        ));
    }

    /**
     * Add base dataLayer for WordPress (works with or without WooCommerce)
     */
    public function add_base_datalayer() {
        if (!GTM_DataLayer_Settings::is_gtm_enabled()) {
            return;
        }

        $data = array(
            'event' => 'pageView',
            'pageType' => $this->get_page_type(),
            'user' => $this->get_user_data(),
            'site' => array(
                'name' => get_bloginfo('name'),
                'language' => get_bloginfo('language'),
            ),
        );

        // Add WooCommerce status
        $data['woocommerce'] = array(
            'active' => gtm_datalayer_is_woocommerce_active(),
        );

        $this->push_to_datalayer($data);
    }

    /**
     * Get user data for data layer
     */
    private function get_user_data() {
        $user_data = array(
            'logged_in' => is_user_logged_in(),
        );

        if (is_user_logged_in() && GTM_DataLayer_Settings::get_option('track_user_id', false)) {
            $current_user = wp_get_current_user();
            $user_data['id'] = $current_user->ID;
            $user_data['email_hash'] = hash('sha256', strtolower(trim($current_user->user_email)));
            $user_data['roles'] = $current_user->roles;
        }

        return $user_data;
    }

    /**
     * Get current page type
     */
    private function get_page_type() {
        // WooCommerce-specific pages (if WooCommerce is active)
        if (gtm_datalayer_is_woocommerce_active()) {
            if (is_product()) {
                return 'product';
            } elseif (is_shop() || is_product_category() || is_product_tag()) {
                return 'category';
            } elseif (is_cart()) {
                return 'cart';
            } elseif (is_checkout()) {
                return 'checkout';
            } elseif (is_account_page()) {
                return 'account';
            } elseif (function_exists('is_order_received_page') && is_order_received_page()) {
                return 'purchase';
            }
        }

        // Standard WordPress pages
        if (is_front_page()) {
            return 'home';
        } elseif (is_single()) {
            return 'post';
        } elseif (is_page()) {
            return 'page';
        } elseif (is_category() || is_tag() || is_archive()) {
            return 'archive';
        } elseif (is_search()) {
            return 'search';
        } elseif (is_404()) {
            return '404';
        } else {
            return 'other';
        }
    }

    /**
     * Push data to dataLayer
     */
    private function push_to_datalayer($data) {
        ?>
        <script>
        window.dataLayer = window.dataLayer || [];
        window.dataLayer.push(<?php echo json_encode($data); ?>);
        <?php if (GTM_DataLayer_Settings::is_debug_mode()): ?>
        console.log('GTM DataLayer Push:', <?php echo json_encode($data); ?>);
        <?php endif; ?>
        </script>
        <?php
    }
}
