(() => {
    class ContactDialog {
        constructor(dialog) {
            this.dialog = dialog;
            this.opener = null;
            this.position = null;

            document.addEventListener('click', event => this.openFrom(event));
            dialog.querySelector('[data-close-contact-dialog]').addEventListener('click', () => dialog.close());
            dialog.addEventListener('click', event => this.dismissBackdrop(event));
            dialog.addEventListener('close', () => this.restore());
        }

        openFrom(event) {
            const opener = event.target.closest('a[href="#contact"][aria-haspopup="dialog"]');
            if (!opener || event.defaultPrevented || event.button !== 0 ||
                event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) {
                return;
            }

            event.preventDefault();
            this.opener = opener;
            this.position = {left: window.scrollX, top: window.scrollY, behavior: 'instant'};
            this.dialog.showModal();
            if (opener.hasAttribute('data-contact-form-opener')) {
                this.dialog.querySelector('#contact-form-panel').open = true;
            }
            document.documentElement.classList.add('nuwa-contact-open');
            window.scrollTo(this.position);
        }

        dismissBackdrop(event) {
            if (event.target !== this.dialog) return;
            const bounds = this.dialog.getBoundingClientRect();

            if (event.clientX < bounds.left || event.clientX > bounds.right ||
                event.clientY < bounds.top || event.clientY > bounds.bottom) {
                this.dialog.close();
            }
        }

        restore() {
            document.documentElement.classList.remove('nuwa-contact-open');

            if (this.opener?.isConnected) {
                this.opener.focus({preventScroll: true});
            }
            window.scrollTo(this.position);
            this.opener = null;
            this.position = null;
        }
    }

    const dialog = document.getElementById('consultation-dialog');
    if (dialog && typeof dialog.showModal === 'function') {
        new ContactDialog(dialog);
    }
})();
