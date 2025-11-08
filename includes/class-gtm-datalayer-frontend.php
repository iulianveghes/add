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
        ));
    }
}
