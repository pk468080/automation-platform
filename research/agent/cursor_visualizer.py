
def install_cursor(page):

    page.evaluate("""
        () => {
            const cursor = document.createElement('div');

            cursor.id = 'test-cursor';

            Object.assign(cursor.style, {
                position: 'fixed',
                width: '18px',
                height: '18px',
                background: 'red',
                border: '2px solid white',
                borderRadius: '50%',
                pointerEvents: 'none',
                zIndex: '99999',
                transform: 'translate(-50%, -50%)',
                left: '20px',
                top: '20px'
            });

            document.body.appendChild(cursor);
        }
    """)


def highlight_element(page, selector):

    page.locator(selector).evaluate("""
        element => {
            const rect = element.getBoundingClientRect();
            const cursor = document.getElementById(
                'test-cursor'
            );

            if (cursor) {
                cursor.style.left =
                    (rect.left + rect.width / 2) + 'px';

                cursor.style.top =
                    (rect.top + rect.height / 2) + 'px';
            }
        }
    """)

