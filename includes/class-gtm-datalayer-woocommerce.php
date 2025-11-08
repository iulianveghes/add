<?php
/**
 * WooCommerce integration and data layer functionality
 */

if (!defined('ABSPATH')) {
    exit;
}

class GTM_DataLayer_WooCommerce {

    private $plugin_name;
    private $version;

    public function __construct($plugin_name, $version) {
        $this->plugin_name = $plugin_name;
        $this->version = $version;
    }

    /**
     * Add base dataLayer with customer and cart info
     */
    public function add_base_datalayer() {
        if (!GTM_DataLayer_Settings::is_gtm_enabled()) {
            return;
        }

        $data = array(
            'event' => 'pageView',
            'pageType' => $this->get_page_type(),
            'user' => $this->get_user_data(),
            'cart' => $this->get_cart_data(),
        );

        $this->push_to_datalayer($data);
    }

    /**
     * Track product detail view
     */
    public function product_detail_view() {
        if (!GTM_DataLayer_Settings::is_event_enabled('product_view')) {
            return;
        }

        global $product;

        if (!$product) {
            return;
        }

        $product_data = $this->get_product_data($product);

        $data = array(
            'event' => 'view_item',
            'ecommerce' => array(
                'currency' => get_woocommerce_currency(),
                'value' => (float) $product->get_price(),
                'items' => array($product_data)
            )
        );

        $this->push_to_datalayer($data);
    }

    /**
     * Track product impressions (product listings)
     */
    public function product_impression() {
        if (!GTM_DataLayer_Settings::is_event_enabled('product_impression')) {
            return;
        }

        global $product;

        if (!$product) {
            return;
        }

        $product_data = $this->get_product_data($product);

        ?>
        <script>
        window.dataLayer = window.dataLayer || [];
        window.dataLayer.push({
            'event': 'view_item_list',
            'ecommerce': {
                'items': [<?php echo json_encode($product_data); ?>]
            }
        });
        </script>
        <?php
    }

    /**
     * Track add to cart
     */
    public function add_to_cart_tracking() {
        if (!GTM_DataLayer_Settings::is_event_enabled('add_to_cart')) {
            return;
        }

        global $product;

        if (!$product) {
            return;
        }

        $product_data = $this->get_product_data($product);

        ?>
        <script>
        jQuery(document).ready(function($) {
            $('.single_add_to_cart_button').on('click', function() {
                var quantity = $('input.qty').val() || 1;
                window.dataLayer = window.dataLayer || [];
                window.dataLayer.push({
                    'event': 'add_to_cart',
                    'ecommerce': {
                        'currency': '<?php echo get_woocommerce_currency(); ?>',
                        'value': <?php echo (float) $product->get_price(); ?> * quantity,
                        'items': [{
                            'item_id': '<?php echo esc_js($product->get_sku() ?: $product->get_id()); ?>',
                            'item_name': '<?php echo esc_js($product->get_name()); ?>',
                            'price': <?php echo (float) $product->get_price(); ?>,
                            'quantity': quantity
                        }]
                    }
                });
            });
        });
        </script>
        <?php
    }

    /**
     * Track begin checkout
     */
    public function begin_checkout() {
        if (!GTM_DataLayer_Settings::is_event_enabled('begin_checkout')) {
            return;
        }

        $cart_items = $this->get_cart_items();
        $cart_total = WC()->cart->get_cart_contents_total();

        $data = array(
            'event' => 'begin_checkout',
            'ecommerce' => array(
                'currency' => get_woocommerce_currency(),
                'value' => (float) $cart_total,
                'items' => $cart_items
            )
        );

        $this->push_to_datalayer($data);
    }

    /**
     * Track purchase completion
     */
    public function purchase_complete($order_id) {
        if (!GTM_DataLayer_Settings::is_event_enabled('purchase')) {
            return;
        }

        if (!$order_id) {
            return;
        }

        $order = wc_get_order($order_id);

        if (!$order) {
            return;
        }

        // Check if already tracked
        if ($order->get_meta('_gtm_tracked')) {
            return;
        }

        $items = array();
        foreach ($order->get_items() as $item) {
            $product = $item->get_product();
            $items[] = array(
                'item_id' => $product->get_sku() ?: $product->get_id(),
                'item_name' => $item->get_name(),
                'price' => (float) $item->get_total() / $item->get_quantity(),
                'quantity' => $item->get_quantity(),
                'item_category' => $this->get_product_categories($product),
            );
        }

        $data = array(
            'event' => 'purchase',
            'ecommerce' => array(
                'transaction_id' => $order->get_order_number(),
                'affiliation' => get_bloginfo('name'),
                'value' => (float) $order->get_total(),
                'tax' => (float) $order->get_total_tax(),
                'shipping' => (float) $order->get_shipping_total(),
                'currency' => $order->get_currency(),
                'coupon' => implode(', ', $order->get_coupon_codes()),
                'items' => $items
            )
        );

        $this->push_to_datalayer($data);

        // Mark as tracked
        $order->update_meta_data('_gtm_tracked', true);
        $order->save();
    }

    /**
     * Get product data for data layer
     */
    private function get_product_data($product, $quantity = 1) {
        return array(
            'item_id' => $product->get_sku() ?: $product->get_id(),
            'item_name' => $product->get_name(),
            'price' => (float) $product->get_price(),
            'quantity' => $quantity,
            'item_category' => $this->get_product_categories($product),
            'item_variant' => $product->is_type('variation') ? implode(' / ', $product->get_variation_attributes()) : '',
        );
    }

    /**
     * Get product categories
     */
    private function get_product_categories($product) {
        $categories = get_the_terms($product->get_id(), 'product_cat');

        if (empty($categories) || is_wp_error($categories)) {
            return '';
        }

        $category_names = array();
        foreach ($categories as $category) {
            $category_names[] = $category->name;
        }

        return implode(', ', $category_names);
    }

    /**
     * Get cart items for data layer
     */
    private function get_cart_items() {
        $items = array();

        if (!WC()->cart) {
            return $items;
        }

        foreach (WC()->cart->get_cart() as $cart_item) {
            $product = $cart_item['data'];
            $items[] = $this->get_product_data($product, $cart_item['quantity']);
        }

        return $items;
    }

    /**
     * Get cart data
     */
    private function get_cart_data() {
        if (!WC()->cart) {
            return array(
                'items_count' => 0,
                'total' => 0,
            );
        }

        return array(
            'items_count' => WC()->cart->get_cart_contents_count(),
            'total' => (float) WC()->cart->get_cart_contents_total(),
            'currency' => get_woocommerce_currency(),
        );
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
        }

        return $user_data;
    }

    /**
     * Get current page type
     */
    private function get_page_type() {
        if (is_product()) {
            return 'product';
        } elseif (is_shop() || is_product_category() || is_product_tag()) {
            return 'category';
        } elseif (is_cart()) {
            return 'cart';
        } elseif (is_checkout()) {
            return 'checkout';
        } elseif (is_order_received_page()) {
            return 'purchase';
        } elseif (is_account_page()) {
            return 'account';
        } elseif (is_front_page()) {
            return 'home';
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
